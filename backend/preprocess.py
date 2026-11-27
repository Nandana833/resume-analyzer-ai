import re
import spacy

nlp = spacy.load("en_core_web_sm")


def clean_text(text):
    text = text.lower()
    text = re.sub(r"http\S+|www\.\S+", " ", text)           # links with http / www
    text = re.sub(r"\S+\.(?:com|org|in)\S*", " ", text)     # links like linkedin.com/in/...
    text = re.sub(r"\S+@\S+", " ", text)                    # emails
    text = re.sub(r"\+?\d{1,3}[\s-]?\d{5}[\s-]?\d{5}|\b\d{10}\b", " ", text)  # phone numbers
    text = re.sub(r"[^a-z0-9+#.\s]", " ", text)             # special characters
    text = re.sub(r"\s+", " ", text).strip()                # extra spaces
    return text


def preprocess(text):
    text = clean_text(text)
    doc = nlp(text)
    tokens = [
        token.lemma_
        for token in doc
        if not token.is_stop
        and not token.is_punct
        and not token.is_space
        and len(token.text) > 1
    ]
    return " ".join(tokens)