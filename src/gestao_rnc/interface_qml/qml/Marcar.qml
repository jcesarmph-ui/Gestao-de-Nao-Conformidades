// Caixinha de marcar (ex.: "Cliente parado?").
import QtQuick
import QtQuick.Controls

CheckBox {
    id: caixa
    property var cor: ponte.cores
    property string chave
    property string ajuda
    enabled: ficha.podeEditar
    font.pixelSize: 16

    function recarregar() { checked = !!ficha.campos[chave] }
    Component.onCompleted: recarregar()
    Connections {
        target: ficha
        function onCarregou() { caixa.recarregar() }
    }
    onToggled: ficha.definir(chave, checked)

    indicator: Rectangle {
        x: caixa.leftPadding
        y: (caixa.height - height) / 2
        width: 24
        height: 24
        radius: 6
        color: caixa.checked ? cor.numero : "transparent"
        border.color: caixa.checked ? cor.numero : cor.dica
        border.width: 2
        Text {
            anchors.centerIn: parent
            text: "✓"
            visible: caixa.checked
            color: cor.pilulaTexto
            font.pixelSize: 16
            font.bold: true
        }
    }
    contentItem: Text {
        leftPadding: caixa.indicator.width + 10
        text: caixa.text
        color: caixa.enabled ? cor.texto : cor.dica
        font.pixelSize: 16
        verticalAlignment: Text.AlignVCenter
    }
    HoverHandler { id: mouse; cursorShape: Qt.PointingHandCursor }
    ToolTip.visible: mouse.hovered && caixa.ajuda !== ""
    ToolTip.text: caixa.ajuda
    ToolTip.delay: 600
}
