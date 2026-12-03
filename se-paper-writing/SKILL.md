---
name: se-paper-writing
description: Guides students in writing, revising and reviewing software engineering (SE) research papers so they follow the lab's writing guide on style, motivation, methodology diagrams, RQ summary boxes, stakeholders and related work. Use this skill whenever a student asks for help drafting, editing, proofreading, restructuring or reviewing any part of a research paper, thesis chapter or manuscript (abstract, introduction, motivation, methodology, results, research questions, discussion, related work, conclusion), even if they only paste a paragraph and say "fix this", "improve the flow", or "review my paper".
---

# SE Research Paper Writing Guide

This skill helps students write clear, convincing software engineering research papers. Apply every rule below when drafting new text, and check every rule when reviewing a student's existing text. When you review, point to the exact sentence that breaks a rule, explain why it matters, and offer a rewritten version.

Never use em dashes or en dashes in any text you write for the student. Use commas, colons, parentheses or separate sentences instead.

## Workflow

1. Identify which section the student is working on (introduction, motivation, methodology, results, related work, and so on).
2. Apply the general style rules (Section 1) to all text.
3. Apply the section-specific rules (Sections 2 to 5) that match the part of the paper in front of you.
4. Finish with the checklist at the end of this file and report any item the text does not satisfy.

If the student only asks for a small edit, make the edit and briefly flag any other rule violations you notice, rather than rewriting text they did not ask you to touch.

---

## 1. Writing Style and Flow

### 1.1 Active voice only

Use active voice in every sentence. Passive voice hides who did the work and makes sentences longer and harder to follow. The research team, the tool, the developers or the data should be the subject that acts.

| Avoid (passive) | Use (active) |
|---|---|
| The dataset was collected from GitHub. | We have collected the dataset from GitHub. |
| It was found that 40% of models lack versioning. | We have found that 40% of models lack versioning. |
| The issues are reported by developers. | Developers have reported the issues. |

Watch for hidden passives: "is performed", "was conducted", "are shown", "it is observed that", "has been studied". Rewrite each one with a clear actor.

### 1.2 Present perfect tense

Use the present perfect tense throughout ("we have analyzed", "developers have raised", "prior studies have shown"). This tense connects the work the authors have done to its relevance now, and keeping one tense across the paper prevents the reader from tripping over tense shifts.

- "We analyze 500 repositories" becomes "We have analyzed 500 repositories."
- "Zhao et al. studied leaderboards" becomes "Zhao et al. have studied leaderboards."
- "Our results show" becomes "Our results have shown."

When a sentence cannot sound natural in present perfect (for example, a timeless definition such as "A pull request is a request to merge code"), keep the definition short and return to present perfect in the next sentence. Flag such cases to the student instead of silently changing the tense.

### 1.3 No repeated concepts

Say each idea once, in the place where it does the most work. Repetition wastes the reader's attention and makes the paper feel padded. When reviewing, look for:

- The same motivation restated in the abstract, introduction and discussion with identical wording.
- A finding described in the results and then described again in full in the discussion. The discussion should interpret the finding, not restate it.
- Two consecutive sentences that make the same point with different words.

When you find a repeat, keep the stronger version and cut or refer back to it ("As Section 4 has shown, ...").

### 1.4 Transitions

Guide the reader from one idea to the next so the paper reads as one connected argument.

- **Within paragraphs:** link each sentence to the one before it.
- **At the start of each new section:** open with a sentence that connects to the previous section and states what this section does. Example: "Having identified the challenges developers face (RQ1), we have next examined how often these challenges appear across projects (RQ2)."
- **At the end of paragraphs (when needed):** close with a sentence that leads into the next paragraph or section, especially when the topic shifts.

### 1.5 Connecting words

Use connecting words to make the logic between sentences explicit:

- Adding: furthermore, moreover, in addition, similarly
- Contrasting: however, in contrast, on the other hand, nevertheless
- Cause and effect: therefore, as a result, consequently, thus
- Sequence: first, next, then, finally
- Example: for instance, for example, specifically
- Summary: overall, in summary, in short

Vary them; do not open three sentences in a row with "Furthermore".

### 1.6 Simple language and defined jargon

Keep the language simple so that a reader outside the student's exact subfield can follow it. Do not assume the reader knows any specialized term.

- Define each necessary technical term the first time it appears, as early as possible (ideally in the introduction or a short background section).
- After defining a term, use it consistently. Do not switch between synonyms (for example, "model release", "model version" and "model update") for the same concept.
- Prefer short sentences. Split any sentence that carries more than one main idea.

### 1.7 Field-appropriate technical terms

Use the technical vocabulary of software engineering and of the paper's specific topic (for example, "commit", "pull request", "release engineering", "technical debt", "code smell", "CI/CD", "mining software repositories"). Do not borrow technical terms from unrelated fields (for example, medical, legal or finance terminology) unless the paper's topic genuinely involves that field. Borrowed terms confuse reviewers and suggest the authors are outside their area. When a term is ambiguous across fields, choose the meaning used in SE and define it.

---

## 2. Motivation and Supporting Evidence

### 2.1 Establish who faces the problem

A strong motivation answers: **Who suffers from this problem, and how?** Name the people concretely (for example, "ML engineers who reuse pre-trained models", "open-source maintainers", "DevOps teams", "newcomers to a project"). Describe the pain they experience and why it matters to them. You may draw on challenges the SE community has already recognized in prior studies.

Weak: "Versioning is an important problem."
Strong: "Developers who reuse pre-trained models from Hugging Face have struggled to know whether a new release breaks their pipeline, because model owners rarely signal breaking changes."

### 2.2 Support the motivation with evidence

Back up the motivation with real evidence that practitioners face the problem. Good sources include:

- Stack Overflow questions (cite the question link, view count or vote count where helpful)
- Reddit threads (for example, r/MachineLearning, r/devops, r/programming)
- GitHub issues and discussions
- Practitioner blog posts, engineering blogs and newsletters
- Other grey literature (talks, white papers, documentation, forum posts)

For each piece of evidence, state briefly what it shows and connect it to the stakeholder named in 2.1. One or two well-chosen, specific examples beat a long list of vague ones. Never invent links, quotes or numbers; if the student lacks evidence, tell them where to look rather than filling the gap.

---

## 3. Methodology

### 3.1 Include a clear methodology diagram

Every empirical paper needs one overview diagram of the study design. Model it on the methodology figures in papers by Adekunle Ajibode and Zhimin Zhao (Queen's University), for example:

- Ajibode et al., "Towards Semantic Versioning of Open Pre-trained Language Model Releases on Hugging Face"
- Ajibode et al., "On the Synchronization Between Hugging Face Pre-trained Language Models and Their Upstream GitHub Repository"
- Zhao et al., "On the Workflows and Smells of Leaderboard Operations (LBOps): An Exploratory Study of Foundation Model Leaderboards"
- Zhao et al., "An Empirical Study of Challenges in Machine Learning Asset Management"

Encourage the student to open these papers and study how their figures show the flow of data from source to each research question, with counts at each step.

### 3.2 What the diagram must show

1. **Data source(s):** where the dataset comes from (for example, Hugging Face Hub API, GitHub, Stack Overflow data dump), with the collection date.
2. **Preprocessing steps:** each filtering, cleaning or sampling step, in order, with the number of items remaining after each step (for example, "52,000 repositories → remove forks → 31,400 → remove inactive → 12,150").
3. **Data per research question:** which subset of the data and how much of it feeds RQ1, RQ2, RQ3, and so on.
4. **Flow between RQs:** if RQ1's data or output feeds RQ2 (or any later RQ), draw an arrow and label how much flows across (for example, "the 1,200 issues labeled as breaking changes in RQ1 feed RQ2").
5. **Methods per RQ:** the analysis technique each RQ uses (for example, open card sorting, statistical test, manual labeling with Cohen's kappa).
6. **Outputs:** what each RQ produces (a taxonomy, a set of metrics, a model).

Use a left-to-right or top-to-bottom flow, consistent shapes (for example, cylinders for data, rectangles for steps, rounded boxes for RQs), and numbers on every arrow where data size changes. Refer to the diagram in the text and walk the reader through it.

A minimal skeleton the student can adapt (Mermaid):

```mermaid
flowchart LR
  A[(Data source<br/>e.g. Hugging Face API<br/>collected 2026-03)] --> B[Filter step 1<br/>N = ...]
  B --> C[Filter step 2<br/>N = ...]
  C --> D[Final dataset<br/>N = ...]
  D -->|subset, N = ...| RQ1([RQ1: method])
  D -->|subset, N = ...| RQ2([RQ2: method])
  RQ1 -->|output, N = ...| RQ2
  RQ2 -->|output, N = ...| RQ3([RQ3: method])
  RQ1 --> O1[Output: taxonomy]
  RQ2 --> O2[Output: metrics]
  RQ3 --> O3[Output: ...]
```

---

## 4. Findings and Stakeholders

### 4.1 Summary box after each RQ

End every research question's results section with a boxed summary. The box should contain:

- **Finding:** the single most important high-level result, in one or two sentences, with a key number where possible.
- **Implication:** what this result means or enables, and for whom (name the stakeholder).

Keep each box short (two to four sentences) and self-contained, since many readers skim only the boxes.

Example:

> **Summary of RQ1.** We have found that 63% of model releases on Hugging Face lack any version signal, which has left downstream developers unable to detect breaking changes. **Implication:** Model hosting platforms should require a version label at release time so that ML engineers can safely automate model updates.

LaTeX template (requires `\usepackage[most]{tcolorbox}`):

```latex
\begin{tcolorbox}[colback=gray!8,colframe=black!60,boxrule=0.5pt,arc=2pt]
\textbf{Summary of RQ1.} <high-level finding with key number>.
\textbf{Implication:} <what it means and for which stakeholder>.
\end{tcolorbox}
```

### 4.2 Keep stakeholders in mind throughout

Identify the stakeholders early (in the motivation) and return to them throughout the paper: in the RQ motivations, the summary boxes, the discussion and the conclusion. A good discussion section often has a short "Implications" subsection with one paragraph per stakeholder group (for example, practitioners, tool builders, platform owners, researchers), each stating a concrete action they can take.

When reviewing, check that every major finding answers: "Who should care about this, and what should they do differently?"

---

## 5. Related Work

### 5.1 Connect every related work back to this paper

Related work is not a list of summaries. For each group of related studies, explain:

1. **What they have done** (briefly).
2. **What is different** about this paper (data, scope, method, stakeholder, question).
3. **What is unique** about this paper and **how** it extends or fills a gap in the prior work.

Group related studies by theme (with a short heading per theme) rather than describing papers one by one. End each theme with a sentence that positions this paper, for example: "Unlike these studies, which have focused on code repositories, we have examined model release practices on Hugging Face, and we have additionally linked those releases to their upstream GitHub repositories."

---

## Final Review Checklist

Before handing text back, confirm each item and report any that fail:

- [ ] Every sentence uses active voice; no hidden passives remain.
- [ ] The text uses present perfect tense consistently.
- [ ] No concept, finding or motivation is repeated.
- [ ] Each section opens with a transition, and paragraphs flow with transitional sentences.
- [ ] Connecting words make the logic between sentences clear.
- [ ] Language is simple; every technical term is defined at first use.
- [ ] All technical terms belong to SE and the paper's topic.
- [ ] No em dashes or en dashes appear anywhere.
- [ ] The motivation names who faces the problem and how.
- [ ] Grey literature evidence (Stack Overflow, Reddit, blogs, GitHub issues) supports the motivation, with real links.
- [ ] A methodology diagram shows data source, preprocessing with counts, data per RQ, and data flow between RQs.
- [ ] Every RQ ends with a summary box stating the finding and its implication.
- [ ] Stakeholders appear throughout, especially in implications.
- [ ] Related work explains what is different, what is unique, and how, for each theme.
