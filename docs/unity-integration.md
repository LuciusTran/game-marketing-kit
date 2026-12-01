# Unity integration

## Install the package

Automatic, together with Unity-MCP and the MCP client configuration:

```bash
python3 integrations/unity/setup_unity.py /path/to/MyUnityGame
```

By hand:

```text
Window → Package Manager → + → Add package from git URL…
https://gitlab.com/dauthangx/dreamy-auto-creative.git?path=/integrations/unity/MarketingCapture
```

Requires Unity 2022.3+ (uses `FindObjectsByType`). No other dependencies.

## Record a take

```csharp
using GameMarketingKit.Capture;

var session = MarketingCaptureSession.Create("/abs/path/Marketing/video/runs/<run-id>", frameCount: 900, fps: 30);
session.HideUi = true;                       // clean full-screen gameplay
session.Register(new MyGame.DragFromCatalogStep());
session.Register(new MyGame.TapAndUseStep());
session.LoadSteps(System.IO.File.ReadAllLines("Marketing/steps/cpi-02.txt"));
session.FrameFields += row => row.Add("budget", MyGame.Economy.Budget);   // optional extra telemetry
session.Begin();                             // in Play mode
```

Or use **Tools → Game Marketing Kit → Capture Window** (step types with a parameterless constructor are found
automatically).

## Step files

```text
# frame op args...         ('_' stands for a space inside an argument)
0   cam 6.8 2.7 4.8 0.01   # built-in: move/zoom Camera.main
4   drag Hero_A 4.3 2.4 12 # game step: drag catalog item to world (4.3, 2.4) over 12 frames
112 drag TNT 5.1 3.6 12
196 tap TNT                # game step: tap an object (selects it like a finger)
212 hold 2                 # game step: press the use/fire button for 2 frames
232 hide                   # built-in: hand leaves
```

Built-ins: `glide X Y N`, `hide`, `cam X Y SIZE SECONDS`, `note TEXT`, `timescale V`.

## Writing game steps

```csharp
public sealed class DragFromCatalogStep : IMarketingStep
{
    public string Op => "drag";

    public void Execute(MarketingCaptureSession s, string[] a)
    {
        var item = a[0].Replace('_', ' ');
        var world = new Vector3(float.Parse(a[1]), float.Parse(a[2]));
        var card = MyGame.Catalog.CardScreenRect(item);                  // where the finger starts
        var drop = MarketingPointer.FromUnityScreen(Camera.main.WorldToScreenPoint(world));
        s.Pointer.GlideTo(card.center, 7, s.CurrentFrame);               // hand approaches
        s.After(7, () =>
        {
            s.Pointer.Press(card.center);
            MyGame.Catalog.BeginDrag(item);                              // the SAME call the UI makes
            s.LogEvent("native_drag_begin", item);
            int n = int.Parse(a[3]);
            for (int i = 1; i <= n; i++)
            {
                var at = Vector2.Lerp(card.center, drop, i / (float)n);
                s.After(i, () => { s.Pointer.DragTo(at); MyGame.Catalog.DragTo(MarketingPointer.ToUnityScreen(at)); });
            }
            s.After(n, () => { MyGame.Catalog.Drop(); s.Pointer.Lift(); s.LogEvent("native_drag_release", item, world); });
        });
    }
}
```

Guidelines:

- Call the method the game's own UI calls; reproduce contextual UI calls too (a tap that should reveal a fire button
  must make the same internal call that shows it).
- Log every consequence you want sound or evidence for (`native_weapon_use` with the weapon's audio clip names,
  `native_explosion`, `native_damage`).
- Put staging (budgets, unlocks, spawn points) in steps that log `staging_*` events and restore their changes.
- Prefer the game's camera controller API over moving `Camera.main` directly when a controller owns the camera.

## Driving it from Claude Code

With an MCP bridge, the agent compiles a small bootstrap snippet that creates the session, registers the game's steps
and calls `Begin()`, then polls `status.json` until the take is complete. See
[`references/unity-adaptation.md`](../skills/game-marketing/references/unity-adaptation.md).
