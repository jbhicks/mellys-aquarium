' GENERATED FILE - do not hand-edit. Produced by
' tools/fish-render/scenery/reef_anchors.py --write, which derives every anchor
' from the shipped layer bytes (REEF-05 item 6: anchors follow geometry).
' Re-run it after any mid/fg layer change; --check asserts the anchors still hit.

function reefAnchorGraze() as object
    return [
        { x: 335.0, y: 564.0, mode: 1, face: -1, busy: false },
        { x: 422.0, y: 440.0, mode: 1, face: -1, busy: false },
        { x: 708.0, y: 473.0, mode: 1, face: 1, busy: false },
        { x: 628.0, y: 477.0, mode: 0, face: 0, busy: false },
        { x: 902.0, y: 476.0, mode: 0, face: 0, busy: false }
    ]
end function

function reefAnchorCleaner() as object
    return [
        { x: 392.0, y: 424.0 },
        { x: 620.0, y: 442.0 },
        { x: 706.0, y: 441.0 },
        { x: 840.0, y: 403.0 },
        { x: 896.0, y: 438.0 }
    ]
end function

function reefAnchorHide() as object
    return [
        { x: 772.0, y: 485.0 },
        { x: 880.0, y: 469.0 },
        { x: 628.0, y: 479.0 }
    ]
end function

function reefAnchorZones() as object
    return [
        { x: 365.0, y: 444.0 },
        { x: 628.0, y: 447.0 },
        { x: 880.0, y: 437.0 }
    ]
end function

function reefAnchorStation() as object
    return { x: 785.0, y: 469.0, top: 479.0 }
end function
