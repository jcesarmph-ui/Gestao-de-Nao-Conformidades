// Botão sol/lua: troca claro/escuro na hora. Tem cara de botão (contorno, clareia, afunda).
import QtQuick
import QtQuick.Controls

Rectangle {
    id: botao
    property var cor
    readonly property bool escuro: ponte.tema === "escuro"
    implicitWidth: 40; implicitHeight: 40
    radius: 20
    color: toque.pressed ? cor.linha : (toque.containsMouse ? cor.mouse : "transparent")
    border.color: cor.dica
    border.width: 1

    Image {
        anchors.centerIn: parent
        anchors.verticalCenterOffset: toque.pressed ? 1 : 0
        width: 22; height: 22
        sourceSize: Qt.size(44, 44)
        source: ponte.icone(botao.escuro ? "light_mode" : "dark_mode", cor.texto)
    }
    MouseArea {
        id: toque
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: ponte.trocarTema()
    }
    ToolTip.visible: toque.containsMouse
    ToolTip.text: botao.escuro ? "Mudar para modo claro" : "Mudar para modo escuro"
    ToolTip.delay: 500
}
