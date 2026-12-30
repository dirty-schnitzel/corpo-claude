---
paths:
  - "<path or glob from the project's root, such as src/api/**>"
---
# <The part of the code these rules are about>

<Loaded only when a session touches a file that `paths` names; without `paths`, in every session. Rules that hold until a
decision changes them, one line each, with the reason, so that a session can judge a case the rule did not foresee. No
state of the work, and nothing that a linter or the code already says.>
- <the rule>, because <the reason> (<the user, date | the document it comes from>)
