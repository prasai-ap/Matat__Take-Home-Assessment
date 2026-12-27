# Tavor Trail Gear — Bilingual AI Support Assistant

A bilingual, retrieval-augmented customer-support assistant built with Python and FastAPI. It answers shopper questions in English and Hebrew using the fictional Tavor Trail Gear help-centre documents, returns supporting source passages, and abstains when the documents do not contain sufficient evidence.

## 1. Setup and run

### Requirements

- Python 3.13
- Git
- A Gemini API key

### Clone the repository

Replace the URL with the public GitHub URL of this repository.

```powershell
git clone <HTPPS_REPOSITORY_LINK_FROM_CODE>
cd Matat__Take Home Assessment
```

### Create the environment and install dependencies

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Configure the API key

```powershell
Copy-Item .env.example .env
```

Edit `.env` and set the variables listed in `.env.example`. At minimum, provide your own `GEMINI_API_KEY` and the Gemini model identifier configured for the project through `GEMINI_MODEL`.

```python
GEMINI_API_KEY=your_actual_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
```

### Build the vector index

```powershell
python -m indexing.build_index
```

This processes the Markdown help documents, creates embeddings, and writes the FAISS index and chunk metadata into `vector_store/`. The generated `vector_store/` directory is local build output and should not be committed if it is ignored by `.gitignore`.

### Start the API

```powershell
uvicorn app.main:app --reload --port 8000
```

The API runs at `http://127.0.0.1:8000`.

Interactive API documentation is available at `http://127.0.0.1:8000/docs`. Use it to send a `POST /ask` request with a JSON body such as:

```json
{
  "question": "How much does standard delivery cost?"
}
```

The response contains the `answer`, `answerable` flag, and up to five `sources`. Each source contains the original document filename and passage text.

## Stretch
To run the evaluation script to run all questions in questions.json and print score
open new terminal then

``` powershell
    cd Matat__Take Home Assessment
    .\.venv\Scripts\Activate.ps1
    cd scripts
    python evaluate.py
```
## 2. Chatbot Interface

The application includes a lightweight, responsive customer-support chatbot interface served directly through FastAPI.

### Interface Features

- Floating chat launcher positioned at the bottom-right corner.
- Expandable chat window with open and close controls.
- Welcome message introducing the Tavor Trail Gear support assistant.
- Support for English and Hebrew conversations.
- Automatic right-to-left text direction for Hebrew messages.
- Dynamic display of user questions and assistant responses.
- Loading indicator while the assistant processes a question.
- Error handling for unsuccessful API requests.
- Responsive layout for desktop and mobile screens.
- Displays only the assistant's answer, keeping retrieved source documents and passages hidden from the customer-facing interface.

### How It Works

1. The customer opens the chat using the floating launcher.
2. The customer enters a question in English or Hebrew.
3. JavaScript sends the question to the FastAPI `/ask` endpoint.
4. The backend processes the question through the RAG pipeline.
5. The assistant's answer is returned and displayed in the chat window.

The frontend is built using vanilla HTML, CSS, and JavaScript without an additional frontend framework.

## 3. Design

### Embedding model

**`dicta-il/neodictabert-bilingual-embed`** is used to embed the document chunks and customer queries.

It was selected for the English–Hebrew requirement, including questions where the supporting document is written in the other language.

The implementation pins a model revision so indexing and query embeddings use a consistent model version. Embeddings are normalized before similarity search.

### Vector store

**FAISS** is used for local similarity search. It keeps the project self-contained and avoids requiring a separately hosted vector database.

Chunk metadata is stored alongside the index so each retrieved passage can be traced to its original Markdown document.

### Language model

**Google Gemini**, accessed through the `google-genai` SDK, is used for both relevance selection and answer generation.

The configured model identifier is read through the `GEMINI_MODEL` setting rather than hard-coded in this README.

The pipeline makes two model calls:

1. **Relevance selection:** Gemini examines up to 10 FAISS candidates and returns the IDs of no more than five passages that directly provide useful evidence for the question. It may return fewer than five or none.
2. **Answer generation:** Gemini receives only the selected passages. It returns a structured answer, an `answerable` flag, and the IDs of passages that directly support the answer.

Pydantic models validate the structured responses. The application validates source IDs before mapping them back to document names and passage text.

If the evidence is insufficient, or no valid supporting source is returned, the application abstains and returns an empty source list.

### Chunking

The Markdown documents are split using a heading-aware, paragraph-based chunking strategy implemented in `indexing/chunk_documents.py`.

The implementation uses the following configuration:

- **Maximum chunk size:** 1,200 characters.
- **Overlap:** Up to 150 characters.
- **Paragraph separation:** Blank lines and Markdown headings.
- **Heading context:** The hierarchical heading structure is preserved and included with the corresponding chunks.

The chunking process works as follows:

1. Markdown headings are detected and tracked in a heading hierarchy, preserving parent and subsection context.
2. Document content is separated into paragraphs while retaining the relevant heading context.
3. Paragraphs exceeding the available chunk size are split at sentence boundaries whenever possible. Word boundaries are used as a fallback.
4. Paragraphs are combined into chunks without exceeding the configured 1,200-character limit.
5. When a chunk boundary is reached, up to 150 characters of trailing context are carried into the next chunk, avoiding arbitrary cuts within sentences or words where possible.

This approach preserves document structure and contextual information while producing manageable passages for embedding and retrieval. It also handles English and Hebrew sentence boundaries.

## 4. Results

The six supplied questions were sent to the FastAPI `/ask` endpoint using `python .\test_api.py`.

All six tests passed for answerability and source-document checks.

| ID | Question | System answer | Source document | Result |
|---|---|---|---|---|
| Q1 | Standard delivery cost and free-delivery threshold | Standard delivery costs 25 NIS and is free for orders above 349 NIS. | `en_02_shipping_policy.md` | Correct |
| Q2 | Summit Club member return period | As a Summit Club member, you have a 30-day return window to return an item for a refund from the delivery date. | `en_03_returns_and_refunds.md` | Correct |
| Q3 | Be'er Sheva branch opening hours on Tuesday | שעות הפתיחה של הסניף בבאר שבע ביום שלישי הן מ-9:30 עד 19:00. | `he_01_branches_and_pickup.md` | Correct |
| Q4 | Two-person tent rental cost and minimum rental period | השכרת אוהל זוגי עולה 60 ₪ ליום, ותקופת ההשכרה המינימלית היא 2 ימים. | `he_04_gear_rental.md` | Correct |
| Q5 | Zipper replacement cost | Replacing a zipper at the repair lab costs 90 NIS. | `he_03_repair_lab.md` | Correct; English question answered from Hebrew source |
| Q6 | Purchase price of the Ridgeline Aravah 2 tent | I do not have enough information in the supplied documents to answer that. | No sources returned | Correct abstention |

## 5. Decision log

- **Embedding model - Bilingual Retrieval** I chose dicta-il/neodictabert-bilingual-embed because it is developed by DICTA (Israel Center for Text Analysis) and is based on NeoDictaBERT-bilingual, which supports both Hebrew and English. The embedding model is fine-tuned for semantic retrieval, making it suitable for a task where customer questions and supporting documents may use different languages.
Another reason for choosing this model was the ability to pin a specific model revision in the implementation. I used a fixed revision so that the same model version is used during indexing and query-time retrieval, maintaining consistency between document and query embeddings.
During testing, English questions successfully retrieved relevant information from Hebrew documents, and Hebrew questions also retrieved relevant English passages.

- **Vector store - FAISS** I chose FAISS because the knowledge base contains only 12 documents, so a lightweight local vector index was sufficient without introducing an external vector database. I also wanted the application to run on a normal laptop without requiring a GPU. Therefore, I used the CPU version of FAISS (`faiss-cpu`). It allows the application to build, save, load, and search the vector index locally. Document metadata, including source filenames and chunk information, is maintained separately in `metadata.json` and mapped back to the retrieved vectors. This keeps the implementation lightweight and makes it easy to trace retrieved passages to their original documents.

- **Retrieval and selection:** During retrieval testing, I noticed that cross-language queries sometimes produced relatively low similarity scores, making it difficult to consistently retrieve the correct supporting passages within the initial top five results. To improve the chances of including the relevant evidence, I increased the candidate retrieval limit to 10. However, passing all 10 candidates to the answer generator could introduce irrelevant context. Therefore, I added a Gemini-based relevance-selection stage that evaluates the candidates against the actual customer question and selects no more than five relevant passages. Only these selected passages are passed to the answer-generation stage. This approach maintains the five-passage limit while reducing irrelevant context.

- **Failed experiment — Fixed top-five retrieval:** Initially, I used FAISS to retrieve only the top five passages based on vector similarity. During testing, I found that the correct standard-delivery passage was ranked sixth, just outside the retrieval limit. As a result, the relevant evidence was not passed to the answer-generation stage, even though it was present in the knowledge base. This showed me that relying only on the initial similarity ranking could miss relevant passages, particularly with cross-language queries. I addressed this by increasing candidate retrieval to 10 and introducing a Gemini-based relevance-selection stage that selects up to five passages before answer generation.

## 6. Limitations

- The evaluation set contains only six predefined questions, with five answerable questions. More varied questions are needed to evaluate performance beyond this small benchmark.
- The reranking evaluation uses expected document names rather than manually labelled relevant chunk IDs. A passage-level benchmark would give a stronger measure of relevance.
- Gemini selection adds a model call, which increases response latency and API usage. The measured 1.47-second average applies only to the recorded run and may vary.
- LLM-based selection can vary between runs. Repeated trials would help assess its consistency.
- The document collection is small. Retrieval behavior on a larger knowledge base has not been tested.
- Hybrid dense and keyword retrieval could be explored for exact product names, model identifiers, and policy terms.

## 7. Time spent

Approximately **21 hours**
This includes implementation, debugging, bilingual API testing, retrieval/reranking evaluation, and documentation.