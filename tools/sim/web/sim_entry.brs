' Sim-only entry point for brs-engine (Roku screensavers use RunScreenSaver).
' This file is intentionally NOT included in the production zip; it is added
' only when tools/package.py is invoked with --sim.
sub Main()
    runAquarium()
end sub
