"""WasteFlow - educational waste chatbot.

Streamlit app that answers "what category is this waste?" using RAG:
waste data in SQLite -> Chroma vector store -> Gemini.

Run:  streamlit run chatbot_app.py
Needs the environment variable GOOGLE_API_KEY (your Gemini API key).
"""
import os
import shutil
import sqlite3

import google.generativeai as genai
import streamlit as st
from langchain.schema import Document
from langchain.vectorstores import Chroma
from langchain_community.embeddings import FastEmbedEmbeddings

# --- Settings ---
DB_PATH = "database.db"
PERSIST_DIRECTORY = "./chroma_langchain_new"
COLLECTION_NAME = "sampah_collection"
EMBEDDING_MODEL = "intfloat/multilingual-e5-large"
GEMINI_MODEL = "gemini-2.0-flash"
TOP_K = 5

# name, category, description
SEED_DATA = [
    ("Daun", "Organik", "Daun-daunan yang gugur dari tanaman"),
    ("Sisa Makanan", "Organik", "Makanan sisa atau bahan makanan yang sudah basi"),
    ("Botol Plastik", "Non-Organik", "Botol minuman berbahan plastik"),
    ("Kertas", "Non-Organik", "Berbagai jenis kertas bekas"),
    ("Kayu", "Organik", "Potongan kayu atau serbuk kayu"),
    ("Kain", "Non-Organik", "Pakaian bekas atau potongan kain"),
    ("Kaleng", "Non-Organik", "Kaleng minuman atau makanan"),
    ("Karet", "Non-Organik", "Barang-barang berbahan karet"),
    ("Kardus", "Non-Organik", "Kardus bekas kemasan"),
    ("Baterai", "B3", "Baterai bekas termasuk limbah berbahaya"),
    ("Elektronik", "B3", "Barang elektronik rusak"),
    ("Kaca", "Non-Organik", "Botol kaca atau pecahan kaca"),
]

GENERAL_INFO = [
    ("definisi_organik",
     "Sampah organik adalah sampah yang berasal dari makhluk hidup dan dapat terurai secara alami"),
    ("definisi_nonorganik",
     "Sampah non-organik adalah sampah yang tidak dapat terurai secara alami dan biasanya berasal dari bahan sintetis"),
    ("definisi_b3",
     "Sampah B3 (Bahan Berbahaya dan Beracun) adalah sampah yang mengandung zat berbahaya bagi kesehatan dan lingkungan"),
]

PROMPT_TEMPLATE = """
Anda adalah ahli pengelolaan sampah. Berikut adalah beberapa informasi tentang berbagai jenis sampah:

{context}

Pertanyaan: "{question}"

Tugas Anda:
1. Identifikasi jenis sampah yang ditanyakan
2. Kategorikan ke dalam Organik, Non-Organik, atau B3
3. Jika tidak yakin, katakan tidak tahu

Format jawaban yang HARUS diikuti:
[Nama Sampah] termasuk dalam kategori [Kategori] karena [Alasan singkat].

Contoh:
Botol plastik termasuk dalam kategori Non-Organik karena terbuat dari bahan sintetis yang tidak dapat terurai secara alami.

Jika tidak ada informasi yang cukup, jawab:
Maaf, saya tidak memiliki informasi cukup tentang [kata kunci pertanyaan]. Mohon berikan deskripsi lebih detail.
"""

# --- Setup ---
st.set_page_config(page_title="Chatbot Sampah", page_icon="♻️")

api_key = os.getenv("GOOGLE_API_KEY")
if not api_key:
    st.error("GOOGLE_API_KEY belum diatur. Atur environment variable GOOGLE_API_KEY terlebih dahulu.")
    st.stop()
genai.configure(api_key=api_key)


# --- Database ---
def init_db():
    """Create the waste table and fill it with seed data on first run."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS sampah (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nama TEXT,
                    jenis TEXT,
                    deskripsi TEXT)""")
    c.execute("SELECT COUNT(*) FROM sampah")
    if c.fetchone()[0] == 0:
        c.executemany("INSERT INTO sampah (nama, jenis, deskripsi) VALUES (?, ?, ?)", SEED_DATA)
    conn.commit()
    conn.close()


def get_sampah():
    """Return all waste items as a list of dicts."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, nama, jenis, deskripsi FROM sampah")
    data = [{"id": r[0], "nama": r[1], "jenis": r[2], "deskripsi": r[3]} for r in c.fetchall()]
    conn.close()
    return data


# --- Retrieval (RAG) ---
@st.cache_resource
def init_vectorstore():
    """Build the Chroma vector store from the database and return a retriever."""
    embeddings = FastEmbedEmbeddings(model_name=EMBEDDING_MODEL)

    # Start from a clean index so documents are not duplicated on restart.
    shutil.rmtree(PERSIST_DIRECTORY, ignore_errors=True)
    os.makedirs(PERSIST_DIRECTORY, exist_ok=True)

    vector_store = Chroma(collection_name=COLLECTION_NAME,
                          embedding_function=embeddings,
                          persist_directory=PERSIST_DIRECTORY)

    documents = [
        Document(
            page_content=f"Nama: {item['nama']}\nJenis: {item['jenis']}\nDeskripsi: {item['deskripsi']}",
            metadata={"source": item["nama"], "jenis": item["jenis"]},
        )
        for item in get_sampah()
    ]
    documents.extend(
        Document(page_content=text, metadata={"source": source, "jenis": "informasi_umum"})
        for source, text in GENERAL_INFO
    )

    vector_store.add_documents(documents)
    vector_store.persist()
    return vector_store.as_retriever(search_type="similarity", search_kwargs={"k": TOP_K})


def retrieve_info(retriever, question):
    """Return (context, error). One of them is always None."""
    try:
        docs = retriever.get_relevant_documents(question)
        if not docs:
            return None, "Tidak menemukan informasi yang relevan di database."

        context = "\n\nInformasi yang ditemukan:\n"
        for i, doc in enumerate(docs, 1):
            source = doc.metadata.get("source", "tidak diketahui")
            context += f"\n[{i}] {doc.page_content}\n(Sumber: {source})"
        return context, None
    except Exception as e:
        return None, f"Terjadi kesalahan saat mengambil informasi: {e}"


# --- Answer generation ---
def ask_gemini(retriever, question):
    """Retrieve context for the question and ask Gemini to categorize the waste."""
    context, error = retrieve_info(retriever, question)
    if error:
        return error

    prompt = PROMPT_TEMPLATE.format(context=context, question=question)
    try:
        model = genai.GenerativeModel(GEMINI_MODEL)
        return model.generate_content(prompt).text.strip()
    except Exception as e:
        return f"Terjadi kesalahan saat memproses pertanyaan: {e}"


# --- UI ---
def main():
    init_db()
    retriever = init_vectorstore()

    st.title("♻️ Chatbot Kategori Sampah")
    st.markdown("""
**Contoh pertanyaan:**
- Botol plastik termasuk sampah apa?
- Bagaimana dengan daun kering?
- Apa yang dimaksud dengan sampah B3?
- Termasuk kategori apa baterai bekas?
""")

    pertanyaan = st.text_input("Masukkan pertanyaan Anda tentang jenis sampah:")
    if not pertanyaan:
        return

    with st.spinner("Mencari informasi..."):
        jawaban = ask_gemini(retriever, pertanyaan)

    if "tidak memiliki informasi cukup" in jawaban or "tidak tahu" in jawaban:
        st.warning(jawaban)
        st.info("""
Tips: Coba gunakan nama yang lebih spesifik, seperti:
- 'Botol minuman plastik' daripada 'botol'
- 'Sisa sayuran' daripada 'sisa makanan'
""")
    elif "Terjadi kesalahan" in jawaban:
        st.error(jawaban)
    else:
        st.success(jawaban)
        st.balloons()


main()
