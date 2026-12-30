# PLAN-dashboard: Step 1

Moved word for word from `PLAN-dashboard.md` (lines 92-126 of it) on 2026-12-20. Not edited after the move: `corpo file-step --verify` on this file checks it.

sha256: 0b4455d5807564317d0a6cbbb75b8518e91cc2f835c88187eeedd52938589ce6
sha256 with plain line feeds: 0b4455d5807564317d0a6cbbb75b8518e91cc2f835c88187eeedd52938589ce6

<!-- moved text below, word for word -->
#### Step 1: report
**Done, every row of the gate is met.** Branch `dashboard`; the tests: 1,084 passed.

**What was built**
- `dash/channel.py`: the shared memory in four parts (state, log, picture, clicks), each with one writer.
- `dash/link.py`: the program's side. It was not in the design: the places where the program publishes are spread over
  four files, and one module for them kept those files almost as they were.
- `combat/decision_log.py`: each decision now holds all choices with their values. A look's record grew by 8.5 % (6,570 to
  7,126 bytes at the median; 12 % was expected).
- `tools/dash/replay.py`: plays a finished run back.

**The gate**
- **G1.1 MET** (`gate_channel.py`, 60 seconds each at 30 and 60 looks a second): 0 torn, 0 repeated, 0 log lines lost, every
  click in order. With a dashboard that was stopped in the middle of a read, the program stopped copying pictures after
  1.0 second, and its own cost did not change.
- **G1.2 MET** (`same_decisions.py`): the nine runs are equal to the last digit, except the clock's figures. One decision
  takes 0.04 to 0.06 ms longer than before (0.27-0.33 -> 0.33-0.38 ms, median).
- **G1.3 MET** (a live run of 592 seconds, 17,647 looks): without a dashboard 0.060 ms median, 0.085 p99, 0.197 at most
  (7,721 looks); with the picture 0.263 / 0.393 / 1.750 ms (3,600 looks). Looks that came late: 30 of 17,647, 0.170 %; in a
  run without the channel 15 of 9,634, 0.156 %. That is 0.01 points worse. At the rate of the other run 27.5 were to be
  expected, and 30 or more come up in 34 % of such runs, so nothing can be concluded from it.
- **G1.4 MET** (`gate_live.py clicks`, 45 clicks in a run): 16.4 ms median, 34.2 ms p99 and at most. All nine buttons do what
  their key does. A button that means nothing at that moment is refused with a line in the log.
- **G1.5 MET at the third try** (`replay.py --check`): 17,890 looks, each once and in order. The first two tries lost one
  look each, always the last: the closing state was written right after it and replaced it before a reader came by. The
  live program had the same fault. Both now leave the last look its time.

**Found and not fixed**
- The memory holds the newest state only. A dashboard that stalls for longer than one look misses that one. The log and the
  clicks cannot get lost this way.

**Questions for the user**
1. The late looks of G1.3 are 0.01 points above the other run's. (a) met, for the reason above; (b) repeat both runs, about
   20 minutes of the computer. Recommended: (a).

