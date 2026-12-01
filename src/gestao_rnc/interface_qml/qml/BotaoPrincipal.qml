// Botão vermelho arredondado: só para a ação principal (regra das cores do usuário).
import QtQuick

Rectangle {
    id: botao
    property var cor
    property string texto
    signal clicado()
    implicitWidth: rotulo.implicitWidth + 52
    implicitHeight: 48
    radius: 24
    color: toque.containsMouse ? cor.principalMouse : cor.principal
    scale: toque.pressed ? 0.97 : 1

    Text {
        id: rotulo
        anchors.centerIn: parent
        text: botao.texto; color: "#ffffff"; font.pixelSize: 17; font.bold: true
        font.letterSpacing: 1
    }
    MouseArea {
        id: toque
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: botao.clicado()
    }
}
