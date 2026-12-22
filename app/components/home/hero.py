from fasthtml.common import *

from app.components.shared.buttons import LinkButton

# The logo, large: three bars that rise on page load, with the numbers from
# the Etsy sample file pinned to them like price tags.
_BARS = """
<svg viewBox="60 30 440 450" role="img" aria-label="Three white bars, the TabulaFlow logo">
  <g class="bar b1"><rect x="155" y="226" width="30" height="167" fill="#C4C4D6"/>
    <polygon points="79,250 155,226 155,393 79,368" fill="#fff"/></g>
  <g class="bar b2"><rect x="249" y="50" width="97" height="373" fill="#C4C4D6"/>
    <polygon points="173,75 249,50 249,423 173,398" fill="#fff"/></g>
  <g class="bar b3"><rect x="380" y="85" width="100" height="379" fill="#C4C4D6"/>
    <polygon points="277,118 380,85 380,464 277,431" fill="#fff"/></g>
</svg>
"""


def _tag(label, value, cls, style):
    return Div(Small(label), value, cls=f"tag {cls}", style=style)


def Hero(chips=()):
    """Full-width indigo band. `chips` is a list of (label, href) for supported marketplaces."""
    return Div(
        Div(
            Div(
                Span("No login. Files deleted when you download.", cls="badge-pill"),
                H1(
                    "Payouts in. Journals out.",
                    cls="text-5xl md:text-7xl font-extrabold leading-[0.95] mt-6 text-white",
                ),
                P(
                    "Drop in a marketplace payout, bank statement or order export. "
                    "Get a balanced QuickBooks, Xero or Excel file back, with the sums checked before you download.",
                    cls="mt-6 text-lg md:text-xl text-indigo-100 max-w-xl leading-snug",
                ),
                Div(
                    LinkButton("Try a converter", "/templates", variant="marker", cls="px-6 py-3 text-base"),
                    LinkButton("Free tools", "/tools", variant="ghost", cls="px-6 py-3 text-base"),
                    cls="mt-8 flex flex-wrap items-center gap-4",
                ),
                Div(
                    P("Reads reports from", cls="text-sm font-semibold text-indigo-200 mb-2"),
                    Div(*[A(label, href=href, cls="chip") for label, href in chips], cls="flex flex-wrap gap-2"),
                    cls="mt-10",
                )
                if chips
                else None,
                cls="md:col-span-7",
            ),
            Div(
                Div(
                    NotStr(_BARS),
                    _tag("Sales", "$192.00", "t1", "left:6%;top:9%;--r:-4deg"),
                    _tag("Fees", "−$14.86", "t2", "left:-2%;top:36%;--r:3deg"),
                    _tag("Refunds", "−$24.00", "t3", "left:60%;top:2%;--r:4deg"),
                    _tag("You get paid", "$178.52", "t4 tag-net", "left:36%;top:84%;--r:-2deg"),
                    cls="stage",
                ),
                P("One day of the Etsy sample file, unpacked.", cls="text-center text-sm text-indigo-200 mt-6"),
                cls="md:col-span-5 mt-14 md:mt-0",
            ),
            cls="max-w-6xl mx-auto px-6 py-14 md:py-20 grid grid-cols-1 md:grid-cols-12 gap-10 items-center",
        ),
        cls="hero-band",
    )
