import os
import hashlib
from pathlib import Path
from datetime import datetime
import joblib
import pandas as pd
import streamlit as st

CATEGORIES = {'Images': {'.bmp', '.tiff', '.webp', '.heic', '.ico', '.png', '.svg', '.gif', '.jpeg', '.jpg'}, 'Documents': {'.doc', '.md', '.txt', '.pdf', '.docx', '.rtf', '.pages'}, 'Spreadsheets': {'.tsv', '.csv', '.xls', '.xlsx', '.numbers'}, 'Presentations': {'.pptx', '.key', '.ppt'}, 'Videos': {'.avi', '.mp4', '.mkv', '.mov', '.webm'}, 'Audio': {'.m4a', '.wav', '.aac', '.flac', '.mp3'}, 'Archives': {'.zip', '.rar', '.7z', '.gz', '.tar'}, 'Programming': {'.tsx', '.html', '.js', '.css', '.ipynb', '.c', '.mjs', '.py', '.jsx', '.cjs', '.java', '.cpp', '.sql', '.ts'}, 'Configuration and Data': {'.yml', '.toml', '.xml', '.json', '.yaml', '.ini', '.plist'}, 'Design and 3D': {'.fig', '.blend', '.stl', '.obj', '.ai', '.fbx', '.glb', '.gltf', '.sketch', '.blend1', '.psd'}, 'Installers': {'.msi', '.dmg', '.pkg', '.exe'}, 'Application Resources': {'.woff', '.code-snippets', '.pak', '.icns', '.sublime-package', '.woff2'}}
EXCLUDED = {'node_modules', '.git', '__pycache__', '.venv', 'venv', '.next', '.cache', '.ipynb_checkpoints'}
FEATURES = ['size_mb', 'file_age_days', 'days_since_modified', 'is_duplicate', 'file_category', 'folder']
MODEL_PATH = Path(__file__).resolve().parent / 'digital_clutter_model.joblib'

def category(ext):
    return next((name for name, extensions in CATEGORIES.items() if ext in extensions), 'No Extension' if not ext else 'Other')

def digest(path):
    try:
        h = hashlib.sha256()
        with open(path, 'rb') as f:
            for chunk in iter(lambda: f.read(65536), b''):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return None

def scan(folders):
    rows = []
    skipped = 0
    now = datetime.now()
    def onerror(error):
        nonlocal skipped
        skipped += 1
    for folder in folders:
        for root, dirs, files in os.walk(Path.home() / folder, onerror=onerror, followlinks=False):
            dirs[:] = [d for d in dirs if d not in EXCLUDED and not (Path(root)/d).is_symlink()]
            for name in files:
                path = Path(root)/name
                try:
                    if path.is_symlink() or not path.is_file():
                        continue
                    m = path.stat()

                    if hasattr(m, "st_birthtime"):
                        created = datetime.fromtimestamp(m.st_birthtime)
                    elif os.name == "nt":
                        created = datetime.fromtimestamp(m.st_ctime)
                    else:
                        created = datetime.fromtimestamp(m.st_mtime)

                    modified = datetime.fromtimestamp(m.st_mtime)
                    rows.append(dict(file_name=name, file_path=str(path), folder=folder, file_category=category(path.suffix.lower()), size_bytes=m.st_size, size_mb=m.st_size/1024**2, file_age_days=(now-created).days, days_since_modified=(now-modified).days))
                except (OSError, AttributeError):
                    skipped += 1
    df = pd.DataFrame(rows)
    if df.empty:
        return df, skipped, 0
    candidates = df['size_bytes'].duplicated(keep=False)
    df['file_hash'] = None
    df.loc[candidates, 'file_hash'] = df.loc[candidates, 'file_path'].map(digest)
    unknown = candidates & df['file_hash'].isna()
    df['is_duplicate'] = (df['file_hash'].notna() & df['file_hash'].duplicated(keep=False)).astype(int)
    # Do not send unknown duplicate status into the trained model.
    df = df.loc[~unknown].copy()
    return df, skipped, int(unknown.sum())

@st.cache_resource
def load_model():
    obj = joblib.load(MODEL_PATH)
    if isinstance(obj, dict):
        model = next((v for v in obj.values() if hasattr(v, 'predict_proba')), None)
    else:
        model = obj
    if model is None or not hasattr(model, 'predict_proba'):
        raise ValueError('No prediction pipeline found in model export.')
    return model

st.set_page_config(page_title='Digital Hoarding Analyzer', page_icon='📁', layout='wide')
st.title('Digital Hoarding Analyzer')
st.write('Identify potential digital clutter using file metadata and machine learning.')
st.caption('Local analysis only. No files are deleted or uploaded by this application.')
with st.sidebar:
    st.header('Scan settings')
    folders = st.multiselect('Folders', ['Downloads', 'Desktop', 'Documents'], default=['Downloads', 'Desktop', 'Documents'])
    start = st.button('Scan files', type='primary', disabled=not folders)
    st.caption('Duplicate status is calculated within the selected folders.')
if start:
    st.session_state.pop('results', None)
    try:
        model = load_model()
        with st.spinner('Scanning files and checking duplicate candidates...'):
            df, skipped, unknown = scan(folders)
            if df.empty:
                st.warning('No eligible files found.')
            else:
                positive = list(model.classes_).index(1)
                df['clutter_probability'] = model.predict_proba(df[FEATURES])[:, positive]
                df['recommendation'] = df['clutter_probability'].map(lambda p: 'Clutter' if p >= .75 else 'Review' if p >= .50 else 'Keep')
                st.session_state['results'] = df
                st.session_state['scan_notes'] = (skipped, unknown)
    except Exception as exc:
        st.error(f'Scan failed: {exc}')
if 'results' not in st.session_state:
    st.info('Select folders and click Scan files to begin.')
    st.stop()
df = st.session_state['results']
skipped, unknown = st.session_state['scan_notes']
if skipped or unknown:
    st.warning(f'Scan errors: {skipped}; files excluded because hashing failed: {unknown}.')
counts = df['recommendation'].value_counts()
cols = st.columns(4)
cols[0].metric('Total analyzed', len(df))
for col, label in zip(cols[1:], ['Keep', 'Review', 'Clutter']):
    col.metric(label, int(counts.get(label, 0)))
a,b = st.columns(2)
with a:
    st.subheader('Recommendation breakdown')
    st.bar_chart(counts.reindex(['Keep','Review','Clutter'], fill_value=0))
with b:
    st.subheader('Storage by recommendation (MiB)')
    st.bar_chart(df.groupby('recommendation')['size_mb'].sum().reindex(['Keep','Review','Clutter'], fill_value=0))
st.caption('Storage totals describe flagged files, not guaranteed recoverable space. Scores are model estimates, not verified probabilities of safe deletion.')
st.subheader('File analysis results')
a,b,c = st.columns(3)
query = a.text_input('Search filenames')
rec = b.selectbox('Recommendation', ['All','Keep','Review','Clutter'])
cat = c.selectbox('Category', ['All'] + sorted(df['file_category'].unique().tolist()))
view = df[df['file_name'].str.contains(query, case=False, regex=False)]
if rec != 'All': view = view[view['recommendation'] == rec]
if cat != 'All': view = view[view['file_category'] == cat]
view = view.sort_values('clutter_probability', ascending=False)
export = view[['file_name','folder','file_category','size_mb','file_age_days','days_since_modified','is_duplicate','clutter_probability','recommendation']].copy()
st.dataframe(export, use_container_width=True, hide_index=True, column_config={'clutter_probability': st.column_config.NumberColumn('Clutter score', format='%.3f'), 'size_mb': st.column_config.NumberColumn('Size (MiB)', format='%.2f')})
st.download_button('Export filtered results (CSV)', export.to_csv(index=False).encode('utf-8'), 'clutter_results.csv', 'text/csv')
st.caption('Review all flagged files manually before taking any action.')
