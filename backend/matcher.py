from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def tfidf_match_score(resume_clean, jd_clean):
    vectorizer = TfidfVectorizer(ngram_range=(1, 2))
    vectors = vectorizer.fit_transform([resume_clean, jd_clean])
    score = cosine_similarity(vectors[0], vectors[1])[0][0]
    return round(score * 100, 2)

from sentence_transformers import SentenceTransformer, util

model = SentenceTransformer("all-MiniLM-L6-v2")


def split_into_chunks(text, size=100):
    words = text.split()
    return [" ".join(words[i:i + size]) for i in range(0, len(words), size)]


def embedding_match_score(resume_text, jd_text):
    resume_chunks = split_into_chunks(resume_text)
    resume_vectors = model.encode(resume_chunks)
    resume_vector = resume_vectors.mean(axis=0)
    jd_vector = model.encode(jd_text)

    score = util.cos_sim(resume_vector, jd_vector).item()
    return round(max(score, 0) * 100, 2)