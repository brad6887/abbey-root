# Session Workflow

## Purpose

Abbey Root development follows a consistent workflow that keeps implementation, documentation, planning, and project history synchronized.

The workflow emphasizes capturing information once and allowing long-term planning documents to be updated through a dedicated review process rather than during every development session.

The long-term goal is for nearly every step of this workflow to be guided or automated by the Abbey toolkit.

---

# Guiding Principles

Every development session should:

- Begin with an understanding of the current project state.
- Focus on one primary objective.
- Capture completed work once.
- Reduce manually maintained documentation.
- Leave the repository in a clean, reproducible state.
- Improve both the project and the workflow used to build it.

---

# Session Lifecycle

A complete development session follows this workflow:

```text
abbey session
        ↓
Review project context
        ↓
Review due recurring reviews
        ↓
Define session objective
        ↓
Complete focused work
        ↓
Maintain session update
        ↓
abbey-end
        ↓
Review generated session update
        ↓
Validate project
        ↓
Commit
        ↓
Push
        ↓
abbey-review
        ↓
Update planning documents
```

Session updates become the operational record of completed work.

Planning documents become the strategic view of the project.

---

# Start of Session

## 1. Synchronize the Repository

Synchronize the local repository with the remote repository.

Confirm:

- Repository is healthy.
- Working tree is clean.
- Current branch is correct.

Future versions of `abbey session` should perform these checks automatically.

---

## 2. Review Project Context

Review current project context.

This may include:

- `PROJECT_STATUS.md`
- `NEXT.md`
- Recent session updates
- Current roadmap
- Outstanding backlog items

Future versions of `abbey session` should summarize this information automatically.

---

## 3. Review Recurring Work

Determine whether recurring project reviews are due.

Examples include:

- AI News review
- Documentation audit
- Dependency review
- Infrastructure review
- Backup verification

Future versions of `abbey session` should recommend overdue reviews automatically.

---

## 4. Define Session Goals

Choose one primary objective.

Examples:

- Documentation
- Automation
- AI
- Website
- Infrastructure
- Networking

Secondary objectives are acceptable, but the session should have one clear focus.

## 5. Capture Session Artifacts

Create the session update and journal from the human-readable session title:

```bash
abbey session capture --title "Session-Aware Slug Workflow"
```

Abbey derives one deterministic slug, stores it in the session update's
`session:` metadata, and uses it for both artifact filenames. When capture
creates a journal, it also records reciprocal `journal:` and `session_update:`
paths in the two artifacts. Use `--slug` only when the derived value needs an
explicit human override:

```bash
abbey session capture \
  --title "Session-Aware Slug Workflow" \
  --slug custom-session-slug
```

Existing positional-slug usage remains supported for backward compatibility.

Initialized projects declare their journal policy in `.abbey/project.yml`.
`required` creates a journal entry for every capture. `event-driven` (the
default for new projects) and `optional` create the session update without a
journal unless `--journal` is supplied. `--no-journal` provides an explicit
one-session override when a required journal is not appropriate. Capture omits
journal-link metadata whenever policy or an override skips journal creation.

---

# During the Session

Development should proceed in small, logical steps.

Recommended practices:

- Commit related work together.
- Keep changes focused.
- Update documentation alongside implementation.
- Record lessons learned immediately.
- Prefer automation over manual work.
- Avoid editing generated documentation directly.

---

# Session Updates

Maintain a session update throughout the development session.

The session update is the primary record of completed work.

Typical sections include:

- Summary
- Completed
- Future Direction
- Impact
- Lessons Learned

Long-term planning documents should not require continual edits during development.

Instead, capture information once in the session update.

---

# End of Session

"Let's close out this Abbey session," or equivalent wording, starts the full
closeout. Explicit completion of a meaningful work session also includes Notion
reconciliation unless the user opts out. Complete the repository session update
and journal under the active policy first, then follow the authoritative Notion
procedure in [AGENTS.md, Step 6](../../AGENTS.md#6-capture). Verify and report the
result under [Step 8](../../AGENTS.md#8-review) and the
[final handoff requirements](../../AGENTS.md#final-handoff).

The lifecycle's commit, push and certification steps apply only when authorized
and their prerequisites are met. Closeout alone does not authorize staging,
committing, pushing, publication or deployment. If the work must remain
uncommitted, use `abbey review` for the read-only pre-commit review and report
commit certification as deferred. Unavailable Notion access does not block
repository capture: provide the private, copy-ready reconciliation handoff.

## 1. Run `abbey-end`

The long-term purpose of `abbey-end` is to gather project information and prepare the session for completion.

Potential inputs include:

- Git status
- Git diff
- Journal entry
- Session metadata
- Existing session update

Future versions should generate a draft session update for review.

`abbey end` requires the latest commit to contain a session update. Journal
certification follows the active project's `workflow.journal.policy`:

- `required` requires a journal entry, except for a reconciliation-only commit
  that modifies existing session updates and leaves every committed update
  both `status: complete` and `reviewed: true`.
- `event-driven` and `optional` allow certification without a journal entry.

Projects without metadata retain Abbey Root's `required` default.

---

## 2. Review the Session Update

Confirm the session update accurately describes:

- Completed work
- Design decisions
- Lessons learned
- Future work

The session update becomes the source document for future planning updates.

---

## 3. Validate the Project

Run appropriate validation.

Examples:

- `abbey doctor`
- Website build
- Test suite
- Documentation validation

---

## 4. Commit

Create a single logical commit representing the completed work.

---

## 5. Push

Synchronize the completed work with the remote repository.

---

## 6. Run `abbey-review`

`abbey-review` examines completed session updates and recommends updates to long-term planning documents.

Examples include:

- `PROJECT_STATUS.md`
- `NEXT.md`
- `BACKLOG.md`
- `ROADMAP.md`

Planning documents become summaries of accumulated project knowledge rather than being edited throughout each development session.

---

# Future Automation

The Abbey toolkit will gradually automate this workflow.

## `abbey session`

Future capabilities:

- Verify repository health.
- Summarize project status.
- Recommend recurring reviews.
- Display planning summaries.
- Recommend next work.
- Resume previous sessions.

---

## `abbey-end`

Future capabilities:

- Analyze Git changes.
- Generate session update drafts.
- Suggest journal updates.
- Recommend commit messages.
- Run validation.
- Build the website.

---

## `abbey-review`

Future capabilities:

- Reconcile session updates into planning documents.
- Detect stale planning information.
- Recommend backlog changes.
- Generate project summaries.
- Update project metrics.

---

# Continuous Improvement

The workflow itself is part of the project.

Every improvement should reduce repetitive work while preserving understanding.

The objective is not simply to automate development, but to create a development environment that continuously improves its own workflow through documentation, automation, and AI.
