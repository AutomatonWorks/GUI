from PySide6.QtWidgets import QComboBox, QStyle, QStyleOptionComboBox, QStylePainter


class ChoiceCombo(QComboBox):
    """A dropdown that can show a fixed text in place of its choice, which it keeps."""

    def __init__(self) -> None:
        super().__init__()
        self._fixedText = ""

    def ShowFixed(self, text: str) -> None:
        self._fixedText = text
        self.setEnabled(text == "")
        self.update()

    def ShownText(self) -> str:
        return self._fixedText or self.currentText()

    def paintEvent(self, event) -> None:
        if self._fixedText == "":
            super().paintEvent(event)
            return
        painter = QStylePainter(self)
        option = QStyleOptionComboBox()
        self.initStyleOption(option)
        option.currentText = self._fixedText
        painter.drawComplexControl(QStyle.ComplexControl.CC_ComboBox, option)
        painter.drawControl(QStyle.ControlElement.CE_ComboBoxLabel, option)
