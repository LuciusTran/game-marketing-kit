# CPI playbook (summary)

The full rules the agent follows are in
[`skills/game-marketing/references/cpi-video.md`](../skills/game-marketing/references/cpi-video.md). In short:

- About **80 % of viewers leave before 3 s**; **hook rate** (≥ 3 s views) of **30 %+** is good; average watch time of
  **5-10 s** is a good benchmark. Design the 3-second version first.
- **Real gameplay only**, minimal editing: transitions only to keep the flow continuous, zoom when the action is small.
- **Hook first, then explain**: strongest real moment at frame 0, then rewind to show how the player gets there.
- **One hook per video**; a batch (for example 5 × 30 s) tests different scenarios — the ad network moves budget to
  the winner.
- Works **muted**; ship real game sound for viewers who unmute.
- Check with `hook_check.py` and watch every video at phone size.

| Time | Purpose |
|---|---|
| 0-3 s | Hook — biggest real moment, already in motion |
| 3-10 s | How to play — the input and its immediate result |
| 10-22 s | Escalation — bigger, more varied use of the mechanic |
| 22-30 s | Payoff — win, destruction, the hook moment for real |
