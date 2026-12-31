import wx


class CappedSizer(wx.Sizer):
    def __init__(self, control: wx.Window, widest: int) -> None:
        super().__init__()
        self.control = control
        self.widest = widest
        self.Add(control)

    def CalcMin(self) -> wx.Size:
        return self.control.GetEffectiveMinSize()

    def RepositionChildren(self, minSize: wx.Size | tuple[int, ...]) -> None:
        room = self.GetSize()
        place = self.GetPosition()
        _, height = minSize
        self.control.SetSize(
            place.x,
            place.y + (room.height - height) // 2,
            min(room.width, self.widest),
            height,
        )
