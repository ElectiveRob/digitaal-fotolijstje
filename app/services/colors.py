"""Kleuren voor de aftelklokken: donkere gradients die goed leesbaar zijn met witte tekst."""
import random

MIN_CONTRAST = 4.5  # WCAG AA voor witte tekst

# Elk item: kleurstops van een gradient (135 graden), van linksboven naar rechtsonder.
_BASE_PALETTE = [
    ["#1d2b64", "#4b3f8f", "#a4508b"],  # indigo naar paars (de oorspronkelijke)
    ["#0f2027", "#203a43", "#2c5364"],  # oceaan
    ["#134e2a", "#1e6b4f", "#2a7f6f"],  # bos
    ["#7a1f2b", "#a8323e", "#c0582b"],  # zonsondergang
    ["#141e30", "#243b55", "#3a5f8a"],  # nachtblauw
    ["#4a0e2e", "#7b1e4f", "#a8326b"],  # bordeaux naar roze
    ["#0b3d40", "#11606a", "#1a7f8e"],  # petrol
    ["#3a1c71", "#7b2d6b", "#b0503d"],  # aubergine naar oranje
]


def _luminance(hex_color: str) -> float:
    def channel(c: int) -> float:
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast_with_white(hex_color: str) -> float:
    return 1.05 / (_luminance(hex_color) + 0.05)


def dim_until_readable(hex_color: str) -> str:
    """Maak een kleur stapsgewijs donkerder tot witte tekst erop goed leesbaar is."""
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    color = hex_color
    while contrast_with_white(color) < MIN_CONTRAST:
        r, g, b = (int(v * 0.95) for v in (r, g, b))
        color = f"#{r:02x}{g:02x}{b:02x}"
    return color


PALETTE = [[dim_until_readable(c) for c in stops] for stops in _BASE_PALETTE]


def assign_colors(titles: list[str], previous: dict[str, int] | None = None,
                  rng: random.Random | None = None, palette_size: int = len(PALETTE)) -> dict[str, int]:
    """Geef elke titel een kleur (index in het palet) voor deze ronde.

    - Liefst elke afteller een eigen kleur; zijn er meer aftellers dan kleuren, dan worden kleuren hergebruikt.
    - Aftellers die na elkaar komen (ook de laatste en de eerste, want ze rouleren) krijgen nooit dezelfde kleur.
    - Waar mogelijk een andere kleur dan in de vorige ronde.
    """
    previous = previous or {}
    rng = rng or random.Random()
    n = len(titles)
    result: dict[str, int] = {}
    order = list(range(palette_size))
    rng.shuffle(order)  # elke ronde een andere verdeling
    used: list[int] = []
    for i, title in enumerate(titles):
        forbidden = set()
        if i > 0:
            forbidden.add(used[i - 1])  # vorige buur
        if n > 2 and i == n - 1:
            forbidden.add(used[0])  # laatste is buur van de eerste
        candidates = [c for c in order if c not in forbidden] or order
        # Voorkeur: ongebruikt en anders dan vorige ronde > ongebruikt > anders dan vorige ronde > alles
        unused = [c for c in candidates if c not in used]
        for pool in (
            [c for c in unused if c != previous.get(title)],
            unused,
            [c for c in candidates if c != previous.get(title)],
            candidates,
        ):
            if pool:
                choice = pool[0]
                break
        used.append(choice)
        result[title] = choice
    return result
