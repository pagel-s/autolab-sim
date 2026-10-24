# Responsive recorded-material replay

The new entrypoint `scripts/serve_contact_cycles_v2.py` composes the unchanged V1
projection, JavaScript and read-only API with a separate responsive HTML root.
It fixes the actual browser001 finding:1000-pixel chart canvases and long SHA/path
strings overflowed the narrower column and overlapped the evidence panel.

Canvas display width follows the column; mobile layouts stack the columns and
wrap controls and provenance. Recorded positions, clocks, force/work values,
independent failed assessment and CPU/synthetic/runtime boundaries are unchanged.
Original146 source and its prototype remain intact. The new root repeats the
same host, source and evidence guards before serving its independently pinned
HTML. All other routes delegate to the original fixed gateway.

This has the same separate component-only admission as V1: actual HTTP/browser
checks do not qualify global runtime stability or construction/dynamics. Physics
workers144/145 stay held for the complete new software qualification.
