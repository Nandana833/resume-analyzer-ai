import sklearn, spacy, pypdf, docx, fastapi
from sentence_transformers import SentenceTransformer

nlp = spacy.load("en_core_web_sm")
print("All set!")