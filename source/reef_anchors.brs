' GENERATED FILE - do not hand-edit. Produced by
' tools/fish-render/scenery/reef_anchors.py --write, which derives every anchor
' from the shipped layer bytes (REEF-05 item 6: anchors follow geometry).
' Re-run it after any mid/fg layer change; --check asserts the anchors still hit.

function reefAnchorGraze() as object
    return [
        { x: 335.0, y: 506.0, mode: 1, face: 1, busy: false },
        { x: 422.0, y: 490.0, mode: 1, face: -1, busy: false },
        { x: 708.0, y: 465.0, mode: 1, face: -1, busy: false },
        { x: 628.0, y: 449.0, mode: 0, face: 0, busy: false },
        { x: 902.0, y: 442.0, mode: 0, face: 0, busy: false }
    ]
end function

function reefAnchorCleaner() as object
    return [
        { x: 392.0, y: 398.0 },
        { x: 620.0, y: 410.0 },
        { x: 706.0, y: 408.0 },
        { x: 840.0, y: 412.0 },
        { x: 896.0, y: 406.0 }
    ]
end function

function reefAnchorHide() as object
    return [
        { x: 596.0, y: 439.0 },
        { x: 1055.0, y: 497.0 },
        { x: 435.0, y: 441.0 }
    ]
end function

function reefAnchorZones() as object
    return [
        { x: 365.0, y: 414.0 },
        { x: 628.0, y: 419.0 },
        { x: 880.0, y: 413.0 }
    ]
end function

function reefAnchorStation() as object
    return { x: 785.0, y: 420.0, top: 430.0 }
end function
