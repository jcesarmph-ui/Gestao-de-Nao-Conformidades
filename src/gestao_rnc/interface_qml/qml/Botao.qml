// Botão comum (secundário): pílula com contorno; clareia com o mouse e afunda ao clicar.
import QtQuick

Rectangle {
    id: botao
    property var cor: ponte.cores
    property string texto
    property string icone: ""
    signal clicado()
    implicitWidth: linha.implicitWidth + 36
    implicitHeight: 42
    radius: 21
    color: toque.pressed ? cor.linha : (toque.containsMouse ? cor.mouse : "transparent")
    border.color: cor.dica
    border.width: 1
    scale: toque.pressed ? 0.98 : 1

    Row {
        id: linha
        anchors.centerIn: parent
        spacing: 8
        Image {
            visible: botao.icone !== ""
            width: 20
            height: 20
            sourceSize: Qt.size(40, 40)
            anchors.verticalCenter: parent.verticalCenter
            source: botao.icone !== "" ? ponte.icone(botao.icone, cor.texto) : ""
        }
        Text {
            text: botao.texto
            color: cor.texto
            font.pixelSize: 15
            anchors.verticalCenter: parent.verticalCenter
        }
    }
    MouseArea {
        id: toque
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: botao.clicado()
    }
}
