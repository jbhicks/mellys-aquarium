' GENERATED FILE - do not hand-edit. Produced by
' tools/fish-render/scenery/reef_anchors.py --write, which derives every anchor
' from the shipped layer bytes (REEF-05 item 6: anchors follow geometry).
' Re-run it after any mid/fg layer change; --check asserts the anchors still hit.

function reefAnchorGraze() as object
    return [
        { x: 351.0, y: 581.0, mode: 1, face: -1, busy: false },
        { x: 414.0, y: 594.0, mode: 1, face: 1, busy: false },
        { x: 692.0, y: 633.0, mode: 1, face: 1, busy: false },
        { x: 628.0, y: 617.0, mode: 0, face: 0, busy: false },
        { x: 902.0, y: 553.0, mode: 0, face: 0, busy: false },
        { x: 282.0, y: 611.0, mode: 0, face: 0, busy: false }
    ]
end function

function reefAnchorCleaner() as object
    return [
        { x: 230.0, y: 554.0 },
        { x: 324.0, y: 598.0 },
        { x: 392.0, y: 529.0 },
        { x: 620.0, y: 583.0 },
        { x: 706.0, y: 623.0 },
        { x: 840.0, y: 539.0 },
        { x: 896.0, y: 508.0 }
    ]
end function

function reefAnchorHide() as object
    return [
        { x: 124.0, y: 537.0 },
        { x: 772.0, y: 623.0 },
        { x: 880.0, y: 556.0 },
        { x: 628.0, y: 619.0 }
    ]
end function

function reefAnchorZones() as object
    return [
        { x: 365.0, y: 534.0 },
        { x: 628.0, y: 587.0 },
        { x: 175.0, y: 565.0 },
        { x: 880.0, y: 524.0 }
    ]
end function

function reefAnchorStation() as object
    return { x: 785.0, y: 610.0, top: 620.0 }
end function
