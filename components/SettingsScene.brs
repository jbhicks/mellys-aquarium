' REL-04 SceneGraph controller for components/SettingsScene.xml.
' Shares pure settings tables and credits text from pkg:/source/settings.brs.

sub init()
    m.statusLabel = m.top.findNode("statusLabel")
    m.menuList = m.top.findNode("menuList")
    m.infoTitle = m.top.findNode("infoTitle")
    m.infoDesc = m.top.findNode("infoDesc")
    m.savedBanner = m.top.findNode("savedBanner")
    m.creditsOverlay = m.top.findNode("creditsOverlay")
    m.creditsBody = m.top.findNode("creditsBody")

    m.items = aquariumSettingsItems()
    m.current = loadAquariumSettings()
    m.creditsVisible = false

    buildCreditsText()
    refreshMenu(0)

    m.menuList.observeField("itemFocused", "onItemFocused")
    m.menuList.observeField("itemSelected", "onItemSelected")
    m.menuList.setFocus(true)
end sub

sub buildCreditsText()
    lines = aquariumCreditsLines()
    body = ""
    for i = 0 to lines.Count() - 1
        if i > 0 then body = body + Chr(10)
        body = body + lines[i]
    end for
    m.creditsBody.text = body
end sub

sub refreshMenu(focusIdx as integer)
    m.statusLabel.text = aquariumStatusSummary(m.current)
    root = CreateObject("roSGNode", "ContentNode")
    for i = 0 to m.items.Count() - 1
        row = root.createChild("ContentNode")
        row.title = aquariumFormatItemLabel(i, m.current)
    end for
    m.menuList.content = root
    if focusIdx >= 0 and focusIdx < m.items.Count() then
        m.menuList.jumpToItem = focusIdx
    end if
    updateInfoPanel(focusIdx)
end sub

sub updateInfoPanel(idx as integer)
    if idx < 0 or idx >= m.items.Count() then return
    m.infoTitle.text = m.items[idx].title
    m.infoDesc.text = m.items[idx].desc
end sub

sub onItemFocused()
    updateInfoPanel(m.menuList.itemFocused)
end sub

sub onItemSelected()
    if m.creditsVisible then return
    idx = m.menuList.itemSelected
    spec = aquariumChoiceSpec(idx)
    if spec = invalid then return
    if spec.kind = "credits" then
        m.creditsVisible = true
        m.creditsOverlay.visible = true
        m.top.setFocus(true)
        print aquariumCreditsLine()
        return
    end if
    aquariumWriteChoice(spec)
    m.current = loadAquariumSettings()
    m.savedBanner.text = "Saved: " + m.items[idx].title
    refreshMenu(idx)
end sub

function onKeyEvent(key as string, press as boolean) as boolean
    if not press then return false
    if m.creditsVisible then
        if key = "back" or key = "OK" then
            m.creditsVisible = false
            m.creditsOverlay.visible = false
            m.menuList.setFocus(true)
            return true
        end if
        return true
    end if
    if key = "back" then
        m.top.closeRequested = true
        return true
    end if
    return false
end function
