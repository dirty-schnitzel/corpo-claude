# PLAN-<topic>: <what it gives, in one line>

<The status block. Its shape and rules: status-block-plan.md in this folder.>

## Decisions in force
<Only what binds a later step or another plan, one line each. A decision that is replaced leaves the list.>
- <the decision> (the user, <date>: "<their words>"; <the section or report that explains it>)

## The goal
<In the user's words, quoted and dated. Then what is different when the plan is done.>

## Requirements
| # | What it must do | How good, how fast | Who said so |
|---|---|---|---|
| R1 | <...> | <a number, or "the user judges it"> | <the user, date / measured in M2> |

**Not part of this plan:** <what a reader might expect here and will not get>

## Measured
<One part per question. What was measured before is cited with its place, not repeated.>
### M1. <the question>
<The answer in one or two sentences. Method, data, sample size, spread (min, max, outliers), what surprised, and the
script or command that gives the number again.>

## Ruled out
- <the idea>: <the measurement or the user's words that rule it out>

## The design
<What will be built and why this way. Name the files. Everything a step needs and no more.>

## Steps
| Step | What exists when it is done | Blocked by | Run as |
|---|---|---|---|
| 1 | <...> | nothing | <model, effort> |

### Step 1: <name>
<What to build, in which files, what to leave alone.>

**Gate**
| Row | What is measured, on what, with which command | Limit | Result |
|---|---|---|---|
| G1.1 | <something another person can run and read the same number from> | <a number> | |

**Prompt.** <What the executor cannot know from the text above: what to read first (M1, the design's part 2), the
first action, data and its place, what changed since the plan was written. The general rules are in /corpo:executor.>
**Goal line** (only when Claude can check every row itself; one line, typed after the session has started):
`/goal every row of step 1's gate has its result written in PLAN-<topic>.md, or step 1 is written there as STOPPED with the numbers of the missed row`

#### Step 1: report
<Written by the executor: what was built, each gate row with its number and command, what was found and not fixed,
questions with options and a recommendation. Headings inside a report are bold text or five # marks, so that
`corpo file-step` can move the whole report.>

## Stop rules
An executor stops, writes down what it saw and asks when:
1. A gate row is missed. No workaround, no softer limit, no other measurement that happens to pass.
2. The step needs a change outside the block's Code line, or in what another plan or area works on.
3. Something under "Measured" or a decision in force turns out to be wrong.
4. A number would be graded on the same data that was used to tune it.
5. <what this plan adds: the damage it must never do, the resource it must not take>

## Questions for the user
1. <the question> - (a) <option> (b) <option>. Recommended: <which, and why>.
