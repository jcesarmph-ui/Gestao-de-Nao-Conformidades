// Rótulo da coluna da esquerda no formulário.
import QtQuick
import QtQuick.Layouts

Text {
    property var cor: ponte.cores
    color: cor.dica
    font.pixelSize: 15
    horizontalAlignment: Text.AlignRight
    Layout.alignment: Qt.AlignRight | Qt.AlignVCenter
    Layout.preferredWidth: 200
}
