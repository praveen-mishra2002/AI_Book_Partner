# Agent Sequence Flow

This sequence shows the agents that the current Streamlit workflow actually calls. The agent roles are Python functions in `book_agents.py`; they are not separate running services. Each function sends a request through the OpenAI Responses API.

```mermaid
sequenceDiagram
    autonumber
    actor Author
    participant App as Streamlit app.py
    participant Director as Book Director Agent
    participant Architect as Book Architect Agent
    participant Research as Research Agent
    participant Qualifier as Research Qualification Agent
    participant Writer as Chapter Writer Agent
    participant Review as Independent Quality Review Panel
    participant Revision as Chapter Revision Agent
    participant Diagram as Diagram Agent
    participant API as OpenAI Responses API
    participant MMD as Mermaid CLI
    participant DOCX as DOCX compiler

    Note over App,API: Agent roles are local functions. Model routing is defined in agent_models.json.
    Author->>App: Submit book inputs
    App->>Director: create_book_brief(inputs)
    Director->>API: Prompt using default model
    API-->>Director: Book brief
    Director-->>App: Brief text
    App->>Architect: create_outline(brief, chapter_count)
    Architect->>API: Prompt using default model
    API-->>Architect: Outline JSON
    Architect-->>App: Chapter plan
    App->>App: Validate outline and checkpoint project

    Author->>App: Choose an unapproved chapter
    App->>Research: research_chapter(brief, chapter_plan)
    Research->>API: Research request with web_search
    API-->>Research: Evidence and source results
    Research-->>App: Research dossier
    App->>Qualifier: qualify_research(brief, chapter_plan, dossier)
    Qualifier->>API: Qualification request with web_search
    API-->>Qualifier: Source checks and evidence assessment
    Qualifier-->>App: PASS or REVISE report
    loop If REVISE and refinement limit remains (default: 1)
        App->>Research: research_chapter(..., qualifier_feedback)
        Research->>API: Refine research with web_search
        API-->>Research: Refined sources and evidence
        Research-->>App: Updated research dossier
        App->>Qualifier: qualify_research(..., updated_dossier)
        Qualifier->>API: Recheck sources and support
        API-->>Qualifier: Updated assessment
        Qualifier-->>App: Updated qualification report
    end

    App->>Writer: write_chapter(brief, plan, dossier, qualification)
    Writer->>API: Draft chapter request
    API-->>Writer: Chapter draft
    Writer-->>App: Draft text
    App->>Review: review_chapter(brief, plan, dossier, draft, qualification)
    Review->>API: Independent review request
    API-->>Review: Review findings
    Review-->>App: PASS or REVISE report
    loop If REVISE and revision rounds remain (default: 3)
        App->>Revision: revise_chapter(draft, review_findings)
        Revision->>API: Rewrite request
        API-->>Revision: Revised draft
        Revision-->>App: Revised chapter text
        App->>Review: review_chapter(updated_draft)
        Review->>API: Review updated draft
        API-->>Review: Updated findings
        Review-->>App: Updated review report
    end

    App->>Diagram: create_diagram(plan, final_draft, dossier)
    Diagram->>API: Mermaid flowchart request
    API-->>Diagram: Mermaid source
    Diagram-->>App: Diagram source
    App->>MMD: Render .mmd file
    MMD-->>App: Diagram PNG
    App->>App: Save artifacts; mark chapter awaiting_author
    App-->>Author: Show draft, evidence, review, and diagram

    alt Author saves edits
        Author->>App: Submit edited draft
        App->>Review: Re-review edited draft
        Review->>API: Review request
        API-->>Review: Updated review
        Review-->>App: Review report
        App->>Diagram: Regenerate diagram from edited draft
        Diagram->>API: Mermaid request
        API-->>Diagram: Updated Mermaid source
        Diagram-->>App: Diagram source
        App->>MMD: Render updated PNG
        MMD-->>App: Updated diagram
    else Author requests a revision
        Author->>App: Submit revision feedback
        App->>Revision: revise_chapter(draft, feedback)
        Revision->>API: Rewrite request
        API-->>Revision: Revised draft
        Revision-->>App: Revised chapter text
        App->>Review: Review revised draft
        Review->>API: Review request
        API-->>Review: Updated review
        Review-->>App: Review report
        App->>Diagram: Regenerate diagram
        Diagram->>API: Mermaid request
        API-->>Diagram: Updated Mermaid source
        Diagram-->>App: Diagram source
        App->>MMD: Render updated PNG
        MMD-->>App: Updated diagram
    else Author approves chapter
        Author->>App: Approve chapter
        App->>App: Mark chapter approved
        App->>DOCX: Compile approved chapters
        DOCX-->>App: Updated manuscript.docx
        opt Every planned chapter is approved
            App->>App: Mark project completed and refresh archive
        end
    end
```

## Model routing

| Agent role | Configured model group |
| --- | --- |
| Book Director Agent | `default` (`gpt-6.2-sol`) |
| Book Architect Agent | `default` (`gpt-6.2-sol`) |
| Research Agent | `default` (`gpt-6.2-sol`) |
| Chapter Writer Agent | `default` (`gpt-6.2-sol`) |
| Chapter Revision Agent | `default` (`gpt-6.2-sol`) |
| Diagram Agent | `default` (`gpt-6.2-sol`) |
| Research Qualification Agent | `citation_validation` (`gpt-6-luna`) |
| Independent Quality Review Panel | `technical_review` (`gpt-6.2-astra`) |

The qualification and review loops are bounded. A non-PASS result can still be approved by the author. `Novelty Review Agent`, `Citation Validation Agent`, `Technical Review Agent`, and `Final Editor Agent` have model-routing entries, but are not direct calls in the current chapter workflow. The qualification agent uses the `citation_validation` model group, and the Independent Quality Review Panel uses `technical_review`.

## Source locations

- `app.py`: `_create_plan`, `_prepare_chapter`, `_refresh_diagram`, `_save_chapter_review`, and `_compile_approved`
- `book_agents.py`: agent functions and API calls
- `agent_models.json`: role-to-model mappings
- `workflow_state.py`: chapter approval and completion state
- `diagram_renderer.py`: Mermaid CLI rendering
- `manuscript.py`: DOCX generation
