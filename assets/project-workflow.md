# Working on a change

## Agree on the behavior

When a product term has two meanings that would lead to different behavior, check the product docs, code and tests first. If the choice is still open, ask one question that distinguishes the meanings. For example, “If I star an article before its text finishes downloading, is it already saved?” Once agreed, record the term, its meaning and any easily confused term in the existing product guide. Use a glossary when the vocabulary spans features. Put the behavior promised for this release in its spec.

When a decision is costly to reverse, its reason would be hard to infer from the code, **and** a credible alternative offered an advantage, propose a short architecture decision record (ADR). After agreement, record the context, choice, reason and trade-off in the project's decision log. For example, keeping a removal marker costs storage but lets an offline device distinguish a deleted favorite from one it has never seen. Routine, reversible choices can stay in the change.

## Plan work that can be demonstrated

Split a multi-step feature into independently demonstrable outcomes. Give each task a “How to demonstrate” line in the project's language with a starting state, an action and an observable result. Name a dependency when the demo needs an earlier task. For example, first star an article, reopen its store and find it starred. A later task can show that article in the favorites list. For infrastructure, the observable result can be a command's exit status and output.

## Reproduce and review

Before implementing behavior, use the agreed acceptance example to name the public project operations, inputs and observable assertion for the first test. If these would settle an open product question, agree on the expected result first. For persistence, star an article, open a new store on the same temporary file, and read its favorites. An assertion that a write method ran cannot establish what survives reopening. Run the test on the original code, make the smallest change for that behavior and rerun it.

For a reproducible defect, use the smallest real project entry point that exercises the failing behavior. Record the setup, one repeatable command, the expected result and the actual failure on the original code. After the fix, run the same command with the same inputs and record the result. If the original check passes, verify its preconditions and assertion before claiming a fix. For an intermittent or device-only symptom, record what was observed and which condition is still missing.

Give each of the following its own verdict, including when the same missing test affects both.

- **Requirements.** For each affected acceptance criterion, link the exact test/assertion or observed result for the relevant revision. Identify partial coverage, failures and unverified behavior. For offline sync, checking device A after removal still leaves device B's state after reconnect unverified.
- **Project conventions.** Name the rule, whether the change follows it, and the evidence from code, lint or focused inspection. For example, a suite with one store violates a project rule requiring two stores for sync changes. Record exceptions or unchecked rules here. Include the build/test result alongside these findings.

## Continue in another session

When handing over ongoing iOS work, point to the task/spec, branch and tested SHA, plus any relevant uncommitted edits. Give the exact project command and result. For an Xcode run, identify the workspace/project, scheme, configuration, test plan and simulator model/runtime used where applicable. Label a planned simulator check as pending. Link the run, log or xcresult that the recipient can access. Include the unresolved criterion, relevant rejected hypothesis and the next concrete step. Reuse the change's existing evidence.

When a problem recurs, look for its cause in the project's existing log before retrying. Record the symptom, evidence, cause or hypothesis, and the outcome of attempts. With the strict test regime, use the configured verification file and registry. Set `Repeat of` to the original cause ID and add the accepted change's entry to that cause's row. Propose one preventive action with an owner and an observable check for the next comparable change. Link the observed outcome when available. In a project without a registry, use the change's evidence for open questions and existing troubleshooting notes for confirmed reusable findings.
