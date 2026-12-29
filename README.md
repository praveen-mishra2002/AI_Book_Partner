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

The chapter master is optional. If provided as a Word document with chapter number, chapter name, intent, and concept columns, the app saves the original and parsed chapter data under `workspace/` and reuses them after restart until the author uploads an update. The master supplies the project chapter count and outline names; the app asks which chapter to start from, skips earlier chapters, and includes the selected chapter's intent and concept in agent context. Without a master, the standard chapter-count input and AI-generated outline are used. The application also stores a `project_state.json` checkpoint and individual artifacts after each workflow stage. An existing manuscript can be uploaded as TXT, Markdown, or DOCX. Use numbered headings such as `Chapter 1: Introduction`, then choose the first chapter for AI work. Earlier chapters are retained as approved; chapter text at and after the selected chapter is kept as a starting draft and goes through the normal research, qualification, review, and author approval checkpoints. Missing later chapters are drafted by the writer agent. Saved projects can be resumed from the sidebar after restarting Streamlit.

## Requirements

- Python 3.11+
- Node.js 22.13+ and npm (the current Mermaid CLI requires this Node.js baseline)
- Mermaid CLI (`mmdc`) available on `PATH`
- OpenAI API key with access to a Responses API model and web search
- Internet access for model calls, research, and source qualification

## Install

Install Node.js LTS and npm first if they are missing. Use the [Node.js downloads page](https://nodejs.org/en/download) or the platform instructions below. The Mermaid CLI package is maintained in the [official Mermaid CLI repository](https://github.com/mermaid-js/mermaid-cli).

### Windows PowerShell

If Node.js and npm are not installed, run this first, then close and reopen PowerShell:

```powershell
winget install --id OpenJS.NodeJS.LTS --exact --source winget --accept-source-agreements --accept-package-agreements
```

If PowerShell cannot find `winget`, install Node.js LTS with the Windows installer from the [Node.js downloads page](https://nodejs.org/en/download). Then run the app setup:

```powershell
node --version
npm --version
npm install --global @mermaid-js/mermaid-cli

# Make npm's global command folder available now and in future PowerShell sessions.
$npmGlobalBin = (npm config get prefix).Trim()
$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
if (($userPath -split ";") -notcontains $npmGlobalBin) {
    $userPath = (($userPath.TrimEnd(";") + ";" + $npmGlobalBin).Trim(";"))
    [Environment]::SetEnvironmentVariable("Path", $userPath, "User")
}
$env:Path = "$npmGlobalBin;$env:Path"
mmdc --version

if (-not (Test-Path .venv\Scripts\python.exe)) { py -m venv .venv }
.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
# Add OPENAI_API_KEY to .env
.venv\Scripts\python.exe -m streamlit run app.py
```

If npm says Puppeteer's install script was skipped, allow that package script and rebuild it:

```powershell
npm config set allow-scripts puppeteer --location=user
npm rebuild --global puppeteer
```

### macOS / Linux

Install Node.js LTS and npm with your OS package manager or a Node.js version manager first. Then use the same terminal to install Mermaid CLI and launch Streamlit so it inherits the npm global command path:

```bash
node --version
npm --version
npm install --global @mermaid-js/mermaid-cli
npm_bin="$(npm prefix --global)/bin"
export PATH="$npm_bin:$PATH"
command -v mmdc
mmdc --version

test -x .venv/bin/python || python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
[ -f .env ] || cp .env.example .env
# Add OPENAI_API_KEY to .env
.venv/bin/python -m streamlit run app.py
```

If npm reports that Puppeteer's install script was skipped, allow the script for Puppeteer and rebuild it:

```bash
npm config set allow-scripts puppeteer --location=user
npm rebuild --global puppeteer
```

The app checks for `mmdc` before preparing a chapter so it does not spend API calls on a workflow that cannot render figures. If Node.js, npm, or Mermaid CLI was just installed, restart the terminal and Streamlit app after updating `PATH`.

## Use

1. Enter Working Title, Book Purpose and Concept, Research Domain and Subject, Target Audience, Writing Style, and Number of chapters. Then optionally upload an Existing Manuscript (TXT, Markdown, or DOCX; up to 20 MB) and a Chapter Master DOCX (up to 2 MB). A supplied master persists under `workspace/` until replaced and asks you to choose the starting chapter. Without a master, the chapter count drives the standard outline. With an existing manuscript, use numbered `Chapter N: Title` headings (including `Chapter ? N: Title`) and choose the first chapter for AI work; the app checks that all earlier chapters are present.
2. Click **Create Project Book**. The app generates the brief and outline.
3. Choose any unapproved chapter and click **Prepare chapter for review**. Imported text is used as the chapter's initial draft; chapters without imported text are drafted by the writer agent. The agents research, qualify, review, and diagram each chapter using the existing workflow safeguards.
4. Verify the chapter draft, research dossier, qualification report, rendered diagram, and AI review. Edit the text and choose **Save edits and re-review**, request changes with **Apply feedback and re-review**, or approve the chapter.
5. Repeat for the remaining chapters. Download the approved manuscript DOCX and project checkpoint ZIP.
6. To continue later, choose the saved project in the sidebar and click **Resume selected project**.

Generated artifacts are stored under `workspace/<project-slug>/`:

- `workspace/chapter_master.docx` and `workspace/chapter_master.json` — persistent original and parsed chapter master, reused until updated

- `project_state.json` and `run_log.json` — resumable state and workflow milestones
- `workflow_trace.jsonl` — detailed timestamped trace of agent calls, full prompts and outputs, model usage, author actions, artifact writes, and exception traces
- `book_brief.md` and `outline.json`
- `references/` ? original existing manuscript upload, when supplied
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
- Manuscript import recognizes numbered chapter headings such as `Chapter ? 1: Title` in paragraphs and separates a trailing Bibliography or References section from the final chapter. DOCX tables, images, and complex layout are not imported into chapter text; the original upload is preserved in the project ZIP.
- Project state is local JSON and files. This MVP is intended for one local author, not concurrent multi-user editing.
- Do not submit confidential or unpublished material unless your data-handling requirements and API settings permit it.
