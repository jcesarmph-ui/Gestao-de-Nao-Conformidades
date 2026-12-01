// Etiqueta colorida pequena (situação da RNC). Fundo amarelo sempre com letra preta.
import QtQuick

Rectangle {
    property string texto
    property color corFundo
    implicitWidth: rotulo.implicitWidth + 18
    implicitHeight: 24
    radius: 8
    color: corFundo
    Text {
        id: rotulo
        anchors.centerIn: parent
        text: parent.texto
        color: parent.corFundo.hslLightness > 0.6 ? "#000000" : "#ffffff"
        font.pixelSize: 12; font.bold: true
    }
}
