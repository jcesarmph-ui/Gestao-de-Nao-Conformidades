// Escolha curta (Sim / Não / N/A): pílulas lado a lado; clicar na escolhida de novo limpa.
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

RowLayout {
    id: escolha
    property var cor: ponte.cores
    property string chave
    property var opcoes: [["sim", "Sim"], ["nao", "Não"]]
    property string valor: ""
    spacing: 8

    function recarregar() { valor = ficha.campos[chave] || "" }
    Component.onCompleted: recarregar()
    Connections {
        target: ficha
        function onCarregou() { escolha.recarregar() }
    }

    Repeater {
        model: escolha.opcoes
        delegate: Rectangle {
            required property var modelData
            readonly property bool marcado: escolha.valor === modelData[0]
            implicitWidth: 84
            implicitHeight: 42
            radius: 21
            opacity: ficha.podeEditar || marcado ? 1 : 0.5
            color: marcado ? cor.pilula : (toque.containsMouse && ficha.podeEditar ? cor.mouse
                                                                                   : cor.campo)
            Text {
                anchors.centerIn: parent
                text: modelData[1]
                color: marcado ? cor.pilulaTexto : cor.texto
                font.pixelSize: 16
                font.bold: marcado
            }
            MouseArea {
                id: toque
                anchors.fill: parent
                hoverEnabled: true
                enabled: ficha.podeEditar
                cursorShape: Qt.PointingHandCursor
                onClicked: {
                    escolha.valor = marcado ? "" : modelData[0]
                    ficha.definir(escolha.chave, escolha.valor)
                }
            }
        }
    }
}
