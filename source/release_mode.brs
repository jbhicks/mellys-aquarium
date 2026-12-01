' Dev tree stays chatty. package.py --store rewrites the return below
' to the silent value inside the Store zip only, so a sideload keeps the soak prints.
function releaseMode() as boolean
    return false
end function
