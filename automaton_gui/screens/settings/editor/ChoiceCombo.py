from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QStyle, QStyleOptionComboBox, QStylePainter

from automaton_gui.screens.settings.schema.ChoiceGroups import IndexOfValue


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

    def Offer(self, value: object, isOffered: bool, fallback: object) -> None:
        row = IndexOfValue(self, value)
        self.view().setRowHidden(row, not isOffered)
        # the arrow keys and the wheel step over a row without flags, a hidden one alone they would pick
        flags = (Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable) if isOffered else Qt.ItemFlag.NoItemFlags
        self.model().item(row).setFlags(flags)
        if (not isOffered) and (self.currentIndex() == row):
            self.setCurrentIndex(IndexOfValue(self, fallback))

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
