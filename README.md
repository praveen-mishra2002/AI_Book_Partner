# Agentic AI Book Authoring System — Local MVP

A local, human-in-the-loop Streamlit application that helps an author develop a researched book manuscript. The app creates a book brief and outline, researches and qualifies evidence chapter by chapter, drafts and reviews each chapter, renders Mermaid diagrams, and assembles approved chapters into a DOCX.

AI research qualification and review are fallible. Authors must verify sources, claims, and similarity risks before publication; this application is not a plagiarism-certification system.

## Workflow

```text
Author inputs
    |
    v
Book Director -> Book Architect
                       |
                       v
                Research Agent
                       |
                       v
             Research Qualifier <--> Research Agent
                       |
                       v
                Chapter Writer
                       |
                       v
        AI Review -> bounded AI revision
                       |
                       v
       Diagram Agent -> Mermaid CLI -> PNG
                       |
                       v
           Author review checkpoint
             /                  \
       request revision        approve
             |                    |
             +--> revise,         +--> save approval,
                  re-review,           prepare next chapter
                  regenerate diagram
                                      |
                                      v
                             DOCX and project ZIP
```

Each specialist is a separately prompted function coordinated by a deterministic Python workflow. Research qualification independently checks source identity and claim support with web search, then returns findings to the researcher for a bounded refinement attempt. A non-passing qualification is shown to the author and remains a visible publication risk.

The chapter master is optional. If provided as a Word document with chapter number, chapter name, intent, and concept columns, the app saves the original and parsed chapter data under `workspace/` and reuses them after restart until the author uploads an update. The master supplies the project chapter count and outline names; the app asks which chapter to start from, skips earlier chapters, and includes the selected chapter's intent and concept in agent context. Without a master, the standard chapter-count input and AI-generated outline are used. The application also stores a `project_state.json` checkpoint and individual artifacts after each workflow stage. Optional intent and concept source chapters can be uploaded as TXT, Markdown, or DOCX and are saved with the project. An existing manuscript can also be uploaded in those formats. Use numbered headings such as `Chapter 1: Introduction`, then choose the first chapter for AI work. Earlier chapters are retained as approved; chapter text at and after the selected chapter is kept as a starting draft and goes through the normal research, qualification, review, and author approval checkpoints. Missing later chapters are drafted by the writer agent. Saved projects can be resumed from the sidebar after restarting Streamlit.

## Requirements

- Python 3.11+
- Node.js and npm
- Mermaid CLI (`mmdc`)
- OpenAI API key with access to a Responses API model and web search
- Internet access for model calls, research, and source qualification

## Install

### Windows PowerShell

```powershell
if (-not (Test-Path .venv\Scripts\python.exe)) { py -m venv .venv }
.venv\Scripts\python.exe -m pip install -r requirements.txt
npm install -g @mermaid-js/mermaid-cli
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
# Add OPENAI_API_KEY to .env
.venv\Scripts\python.exe -m streamlit run app.py
```

### macOS / Linux

```bash
test -x .venv/bin/python || python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
npm install -g @mermaid-js/mermaid-cli
[ -f .env ] || cp .env.example .env
# Add OPENAI_API_KEY to .env
.venv/bin/python -m streamlit run app.py
```

Mermaid CLI must be available as `mmdc` on `PATH`. The app checks for it before preparing a chapter so it does not spend API calls on a workflow that cannot render figures.

## Use

1. Optionally upload a chapter master DOCX with chapter number, chapter name, intent, and concept. This upload persists under `workspace/` and remains active until replaced. Enter the working title, book purpose/concept, research domain and subject, audience, and tone. With a master, select the starting chapter. Without one, enter the chapter count. Optionally upload intent and concept source chapters or notes (TXT, Markdown, or DOCX; up to 1 MB each). To continue an existing book, upload its manuscript (TXT, Markdown, or DOCX; up to 10 MB) with numbered `Chapter N: Title` headings and choose the first chapter for AI work. The app checks that all earlier chapters are present.
2. Click **Create book project**. The app generates the brief and outline.
3. Choose any unapproved chapter and click **Prepare chapter for review**. Imported text is used as the chapter's initial draft; chapters without imported text are drafted by the writer agent. The agents research, qualify, review, and diagram each chapter using the existing workflow safeguards.
4. Verify the chapter draft, research dossier, qualification report, rendered diagram, and AI review. Edit the text and choose **Save edits and re-review**, request changes with **Apply feedback and re-review**, or approve the chapter.
5. Repeat for the remaining chapters. Download the approved manuscript DOCX and project checkpoint ZIP.
6. To continue later, choose the saved project in the sidebar and click **Resume selected project**.

Generated artifacts are stored under `workspace/<project-slug>/`:

- `workspace/chapter_master.docx` and `workspace/chapter_master.json` — persistent original and parsed chapter master, reused until updated

- `project_state.json` and `run_log.json` — resumable state and workflow milestones
- `workflow_trace.jsonl` — detailed timestamped trace of agent calls, full prompts and outputs, model usage, author actions, artifact writes, and exception traces
- `book_brief.md` and `outline.json`
- `references/` — uploaded intent, concept, and original manuscript source files
- `research/` — research dossiers and qualification reports
- `chapters/` — chapter drafts
- `diagrams/` — Mermaid source and rendered PNGs
- `reviews/` — AI review reports
- `manuscript.docx` — chapters approved so far (final after all approvals)
- `workspace/<project-slug>.zip` — portable project checkpoint archive

`workspace/_application/workflow_trace.jsonl` captures project form submissions and validation failures that occur before a project folder exists. Detailed trace files contain full author inputs, uploaded text, model prompts, model responses, and error details. Project traces stay in the local project folder and are included in project ZIP archives. Treat the trace and ZIP as confidential manuscript material; they can grow substantially for long books. The configured API key value is not written to the trace, though secrets pasted into author-provided text can be logged as content.

## Configuration

Set these in `.env`:

- `OPENAI_API_KEY` — required
- `MAX_REVISION_ROUNDS` — AI review revision attempts per chapter; defaults to `3`
- `MAX_RESEARCH_REFINEMENTS` — research improvements requested after qualification; defaults to `1`

Agent model routing is centralized in [`agent_models.json`](agent_models.json). The default model is `gpt-6.2-sol`; technical and novelty review plus final editing use `gpt-6.2-astra`, and citation validation uses `gpt-6-luna`. Map an agent role to a model group there when adding or reclassifying agents. Unlisted roles use the default model.

Restart Streamlit after changing `.env`. The API client is initialized when first used, after the application loads environment settings.

## Limitations

- Researcher and qualifier are prompted AI roles; qualification is not independent human fact-checking or proof that a source is authentic.
- AI reviews cannot determine plagiarism or legal originality. Use a licensed similarity service when your publication process requires one.
- Source discovery can be incomplete or stale. Verify citations and claims before publication.
- The DOCX renderer supports basic Markdown headings, lists, bold text, and embedded PNG diagrams. Complex Markdown tables and rich formatting are not fully supported.
- Manuscript import recognizes numbered chapter headings in paragraphs. DOCX tables, images, and complex layout are not imported into chapter text; the original upload is preserved in the project ZIP.
- Project state is local JSON and files. This MVP is intended for one local author, not concurrent multi-user editing.
- Do not submit confidential or unpublished material unless your data-handling requirements and API settings permit it.
