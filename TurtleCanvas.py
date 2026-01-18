import tkinter as tk
import turtle

# ---------------- L-system engine ----------------

def expand_lsystem(axiom: str, rules: dict, iterations: int) -> str:
    s = axiom
    for _ in range(iterations):
        # Parallel rewriting: build a brand-new string from the old one
        s = "".join(rules.get(ch, ch) for ch in s)
    return s

def parse_rules(text: str) -> dict:
    """
    Accepts rules in lines like:
        F:F+F--F+F
        X:F[+X]F[-X]+X
    Also accepts semicolon-separated:  F:F+F; X:...
    Ignores blank lines and whitespace around tokens.
    """
    rules = {}
    # allow both newlines and semicolons as separators
    raw_parts = []
    for line in text.splitlines():
        raw_parts.extend(line.split(";"))
    for part in raw_parts:
        part = part.strip()
        if not part:
            continue
        if ":" not in part:
            raise ValueError(f"Bad rule format (missing ':') -> {part!r}")
        left, right = part.split(":", 1)
        left = left.strip()
        right = right.strip()
        if len(left) != 1:
            raise ValueError(f"Rule symbol must be exactly 1 character -> {left!r}")
        rules[left] = right
    return rules

def clamp01(x: float) -> float:
    if x < 0.0:
        return 0.0
    if x > 1.0:
        return 1.0
    return x

def gradient_color(t: float):
    """
    Simple pleasant gradient using only stdlib.
    t in [0,1]. Returns (r,g,b) floats in [0,1].
    """
    t = clamp01(t)
    # dark teal -> green -> yellow-ish
    r = 0.10 + 0.70 * (t ** 1.2)
    g = 0.20 + 0.75 * (t ** 0.9)
    b = 0.25 + 0.35 * ((1.0 - t) ** 0.8)
    return (clamp01(r), clamp01(g), clamp01(b))

# ---------------- GUI app ----------------

class LSystemApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("The L-System Fractal Architect (tkinter + turtle)")

        # Layout: left = turtle canvas, right = controls
        self.main = tk.Frame(root)
        self.main.pack(fill="both", expand=True)

        self.left = tk.Frame(self.main)
        self.left.pack(side="left", fill="both", expand=True)

        self.right = tk.Frame(self.main, padx=10, pady=10)
        self.right.pack(side="right", fill="y")

        # Turtle lives in a Tk canvas
        self.canvas = tk.Canvas(self.left, width=900, height=700, bg="white")
        self.canvas.pack(fill="both", expand=True)

        self.screen = turtle.TurtleScreen(self.canvas)
        self.screen.bgcolor("white")

        self.t = turtle.RawTurtle(self.screen)
        self.t.hideturtle()
        self.t.speed(0)
        self.t.pensize(1)

        # Controls
        tk.Label(self.right, text="Input Dashboard", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 8))

        self._labeled_entry("Axiom", default="F", attr_name="axiom_entry")
        self._labeled_text("Rule Set (Symbol:Replacement)", default="F:F+F--F+F", attr_name="rules_text", height=6)

        self._labeled_entry("Angle (degrees)", default="60", attr_name="angle_entry")
        self._labeled_entry("Iterations (N)", default="4", attr_name="iter_entry")
        self._labeled_entry("Step length", default="6", attr_name="step_entry")
        self._labeled_entry("Start X", default="0", attr_name="startx_entry")
        self._labeled_entry("Start Y", default="-250", attr_name="starty_entry")
        self._labeled_entry("Start heading (deg)", default="0", attr_name="heading_entry")

        self.gradient_var = tk.BooleanVar(value=True)
        tk.Checkbutton(self.right, text="Recursive Gradient (color depth)", variable=self.gradient_var).pack(anchor="w", pady=(6, 2))

        self.branch_var = tk.BooleanVar(value=True)
        tk.Checkbutton(self.right, text="Enable [ ] Branching (push/pop)", variable=self.branch_var).pack(anchor="w", pady=(2, 8))

        btns = tk.Frame(self.right)
        btns.pack(fill="x", pady=(6, 0))

        tk.Button(btns, text="Generate", command=self.generate).pack(side="left", fill="x", expand=True)
        tk.Button(btns, text="Clear", command=self.clear).pack(side="left", fill="x", expand=True, padx=(6, 0))

        self.status = tk.Label(self.right, text="", fg="black", wraplength=280, justify="left")
        self.status.pack(anchor="w", pady=(10, 0))

        # Quick presets
        tk.Label(self.right, text="Quick Presets", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(14, 4))
        tk.Button(self.right, text="Koch Snowflake (classic)", command=self.preset_koch).pack(fill="x")
        tk.Button(self.right, text="Fractal Plant (branching)", command=self.preset_plant).pack(fill="x", pady=(4, 0))

        self.set_status("Ready.")

    def _labeled_entry(self, label, default="", attr_name=""):
        box = tk.Frame(self.right)
        box.pack(fill="x", pady=3)
        tk.Label(box, text=label).pack(anchor="w")
        e = tk.Entry(box)
        e.pack(fill="x")
        e.insert(0, default)
        setattr(self, attr_name, e)

    def _labeled_text(self, label, default="", attr_name="", height=5):
        box = tk.Frame(self.right)
        box.pack(fill="x", pady=3)
        tk.Label(box, text=label).pack(anchor="w")
        t = tk.Text(box, height=height, width=32)
        t.pack(fill="x")
        t.insert("1.0", default)
        setattr(self, attr_name, t)

    def set_status(self, msg, error=False):
        self.status.config(text=msg, fg=("red" if error else "black"))

    def clear(self):
        self.t.clear()
        self.screen.update()
        self.set_status("Cleared.")

    def preset_koch(self):
        # Standard Koch curve; with 3 sides it becomes a snowflake if you draw a triangle manually.
        self.axiom_entry.delete(0, "end")
        self.axiom_entry.insert(0, "F--F--F")
        self.rules_text.delete("1.0", "end")
        self.rules_text.insert("1.0", "F:F+F--F+F")
        self.angle_entry.delete(0, "end")
        self.angle_entry.insert(0, "60")
        self.iter_entry.delete(0, "end")
        self.iter_entry.insert(0, "4")
        self.step_entry.delete(0, "end")
        self.step_entry.insert(0, "4")
        self.startx_entry.delete(0, "end")
        self.startx_entry.insert(0, "0")
        self.starty_entry.delete(0, "end")
        self.starty_entry.insert(0, "-220")
        self.heading_entry.delete(0, "end")
        self.heading_entry.insert(0, "0")
        self.branch_var.set(True)
        self.gradient_var.set(True)
        self.set_status("Loaded preset: Koch Snowflake.")

    def preset_plant(self):
        # Classic "fractal plant" style using X as a non-drawing symbol
        self.axiom_entry.delete(0, "end")
        self.axiom_entry.insert(0, "X")
        self.rules_text.delete("1.0", "end")
        self.rules_text.insert("1.0", "X:F[+X]F[-X]+X\nF:FF")
        self.angle_entry.delete(0, "end")
        self.angle_entry.insert(0, "25")
        self.iter_entry.delete(0, "end")
        self.iter_entry.insert(0, "6")
        self.step_entry.delete(0, "end")
        self.step_entry.insert(0, "4")
        self.startx_entry.delete(0, "end")
        self.startx_entry.insert(0, "0")
        self.starty_entry.delete(0, "end")
        self.starty_entry.insert(0, "-300")
        self.heading_entry.delete(0, "end")
        self.heading_entry.insert(0, "90")
        self.branch_var.set(True)
        self.gradient_var.set(True)
        self.set_status("Loaded preset: Fractal Plant (branching).")

    def generate(self):
        try:
            axiom = self.axiom_entry.get().strip()
            rules = parse_rules(self.rules_text.get("1.0", "end"))
            angle = float(self.angle_entry.get().strip())
            n = int(self.iter_entry.get().strip())
            step = float(self.step_entry.get().strip())
            sx = float(self.startx_entry.get().strip())
            sy = float(self.starty_entry.get().strip())
            heading = float(self.heading_entry.get().strip())

            if n < 0:
                raise ValueError("Iterations must be >= 0.")
            if not axiom:
                raise ValueError("Axiom cannot be empty.")
            if step <= 0:
                raise ValueError("Step length must be > 0.")

        except Exception as e:
            self.set_status(f"Input error: {e}", error=True)
            return

        # Expand L-system
        try:
            final_str = expand_lsystem(axiom, rules, n)
        except Exception as e:
            self.set_status(f"Expansion error: {e}", error=True)
            return

        # Draw
        self.t.clear()
        self.t.up()
        self.t.goto(sx, sy)
        self.t.setheading(heading)
        self.t.down()

        # Real-time optimization
        self.screen.tracer(0, 0)  # draw everything instantly (no per-step animation)

        # Enable full RGB color control
        self.screen.colormode(1.0)

        stack = []
        use_branch = self.branch_var.get()
        use_gradient = self.gradient_var.get()

        L = len(final_str)
        if L == 0:
            self.set_status("Nothing to draw (expanded string is empty).", error=True)
            return

        # Basic parser:
        # F forward
        # + turn right
        # - turn left
        # [ push state
        # ] pop state
        for i, ch in enumerate(final_str):
            if use_gradient and (ch == "F"):
                # Color based on progress through the command stream
                self.t.pencolor(gradient_color(i / max(1, L - 1)))

            if ch == "F":
                self.t.forward(step)
            elif ch == "+":
                self.t.right(angle)
            elif ch == "-":
                self.t.left(angle)
            elif ch == "[" and use_branch:
                stack.append((self.t.position(), self.t.heading()))
            elif ch == "]" and use_branch:
                if stack:
                    pos, head = stack.pop()
                    self.t.up()
                    self.t.goto(pos)
                    self.t.setheading(head)
                    self.t.down()
                # if stack empty, ignore safely (robustness)
            else:
                # Other symbols (like X) are ignored by the turtle
                pass

        self.screen.update()
        self.set_status(f"Done. Iterations={n}, length={L} chars. Stack leftover={len(stack)}.")

# ---------------- run ----------------

if __name__ == "__main__":
    root = tk.Tk()
    app = LSystemApp(root)
    root.mainloop()
