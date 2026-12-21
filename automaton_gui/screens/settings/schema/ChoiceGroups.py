from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics
from PySide6.QtWidgets import QComboBox, QStyle, QStyledItemDelegate, QStyleOptionViewItem

from automaton_gui.runtime import GUIConstants as gc
from automaton_gui.screens.settings.schema.SettingsSchema import Setting
from automaton_gui.theme.Palettes import HexOf
from automaton_gui.theme.Theme import theme

# Dropdown extras for a ChoiceSetting: each ChoiceGroup becomes a small heading with a thin rule after it,
# an item the keys and the mouse step over, and an option's note is drawn in small muted text after its label.

HEADER_ROLE = Qt.ItemDataRole.UserRole + 2
NOTE_ROLE = Qt.ItemDataRole.UserRole + 3
SMALL_FONT_SIZE = gc.FONT_LIST - 3
HEADER_HEIGHT = 20
HEADER_PADDING = 10
HEADER_RULE_GAP = 6
NOTE_GAP = 8


def _SmallFont(base: QFont) -> QFont:
    font = QFont(base)
    font.setPointSize(SMALL_FONT_SIZE)
    return font


class ChoiceGroupDelegate(QStyledItemDelegate):
    """Draws the group headings and the option notes; the options keep the stock look."""

    def sizeHint(self, option, index) -> QSize:
        size = super().sizeHint(option, index)
        if index.data(HEADER_ROLE):
            size.setHeight(HEADER_HEIGHT)
        elif index.data(NOTE_ROLE):
            size.setWidth(size.width() + NOTE_GAP + QFontMetrics(_SmallFont(option.font)).horizontalAdvance(index.data(NOTE_ROLE)))
        return size

    def paint(self, painter, option, index) -> None:
        if index.data(HEADER_ROLE):
            self._PaintHeading(painter, option, index)
            return
        super().paint(painter, option, index)
        note = index.data(NOTE_ROLE)
        if note:
            self._PaintNote(painter, option, index, note)

    def _PaintHeading(self, painter, option, index) -> None:
        pal = theme.palette
        font = _SmallFont(option.font)
        text = str(index.data(Qt.ItemDataRole.DisplayRole))
        rect = option.rect.adjusted(HEADER_PADDING, 0, -HEADER_PADDING, 0)
        ruleLeft = rect.left() + QFontMetrics(font).horizontalAdvance(text) + HEADER_RULE_GAP
        ruleY = rect.center().y() + 1
        painter.save()
        painter.setFont(font)
        painter.setPen(QColor(HexOf(pal.subtle)))
        painter.drawText(rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, text)
        if ruleLeft < rect.right():
            painter.setPen(QColor(HexOf(pal.sep)))
            painter.drawLine(ruleLeft, ruleY, rect.right(), ruleY)
        painter.restore()

    def _PaintNote(self, painter, option, index, note: str) -> None:
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        style = opt.widget.style() if opt.widget is not None else None
        if style is None:
            return
        textRect = style.subElementRect(QStyle.SubElement.SE_ItemViewItemText, opt, opt.widget)
        # the item's own font: the popup widget reports a smaller one than the stylesheet draws with
        labelFont = opt.font
        left = textRect.left() + QFontMetrics(labelFont).horizontalAdvance(opt.text) + NOTE_GAP
        painter.save()
        painter.setFont(_SmallFont(labelFont))
        painter.setPen(QColor(HexOf(theme.palette.subtle)))
        noteRect = textRect.adjusted(left - textRect.left(), 0, 0, 0)
        painter.drawText(noteRect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, note)
        painter.restore()


def FillCombo(combo: QComboBox, s: Setting) -> None:
    headings = dict(s.groups)
    for position, (value, label, note) in enumerate(zip(s.values, s.labels, s.notes)):
        if position in headings:
            _AddHeading(combo, headings[position])
        combo.addItem(label, value)
        if note:
            combo.setItemData(combo.count() - 1, note, NOTE_ROLE)
    needsDelegate = bool(s.groups) or any(s.notes)
    if needsDelegate and not isinstance(combo.itemDelegate(), ChoiceGroupDelegate):
        combo.setItemDelegate(ChoiceGroupDelegate(combo))


def _AddHeading(combo: QComboBox, title: str) -> None:
    combo.addItem(title)
    row = combo.count() - 1
    combo.model().item(row).setFlags(Qt.ItemFlag.NoItemFlags)
    combo.setItemData(row, True, HEADER_ROLE)


# The combo row holding this value, -1 when no option has it
def IndexOfValue(combo: QComboBox, val: object) -> int:
    for row in range(combo.count()):
        if (not combo.itemData(row, HEADER_ROLE)) and (str(combo.itemData(row)) == str(val)):
            return row
    return -1
