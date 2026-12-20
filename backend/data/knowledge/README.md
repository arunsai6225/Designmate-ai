# Design knowledge sources

This folder contains original educational summaries with source metadata in Markdown front matter. Use the `source_url` field for authoritative references and `retrieval_date` for the date that reference was checked. Do not present these summaries as verbatim quotations or as a substitute for the linked standard.

Supported files are Markdown, UTF-8 text, and text-based PDF. Re-index the folder from the backend environment after adding or changing documents:

```powershell
cd backend
python -m app.rag.ingest
```

Chunks are stored in the persistent ChromaDB collection configured by `CHROMA_PERSIST_DIRECTORY`; generated vector files are runtime data and should not be committed.
