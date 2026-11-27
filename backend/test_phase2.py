from extractor import extract_text
from preprocess import preprocess

raw = extract_text("sample_resume.pdf")   # change to your file name

print("----- RAW TEXT (first 500 characters) -----")
print(raw[:500])

clean = preprocess(raw)

print("\n----- CLEANED TEXT (first 500 characters) -----")
print(clean[:500])

print("\nWords before:", len(raw.split()))
print("Words after:", len(clean.split()))