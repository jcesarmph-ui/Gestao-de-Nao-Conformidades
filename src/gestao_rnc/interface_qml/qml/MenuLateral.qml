// Menu à esquerda: logo, páginas (a aberta vira uma "pílula" azul) e a versão embaixo.
import QtQuick
import QtQuick.Layouts

Rectangle {
    id: menu
    property var cor: ponte.cores
    property int atual: ponte.paginaAtual
    gradient: Gradient {
        GradientStop { position: 0; color: cor.menuTopo }
        GradientStop { position: 1; color: cor.menuBase }
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 14
        spacing: 6

        Image {
            source: ponte.logo
            visible: source != ""
            Layout.preferredHeight: 56
            Layout.maximumWidth: 220
            fillMode: Image.PreserveAspectFit
            smooth: true; mipmap: true
            Layout.leftMargin: 6
        }
        Text {
            text: "GESTÃO RNC"; color: cor.menuTexto; font.pixelSize: 18; font.bold: true
            Layout.leftMargin: 8; Layout.topMargin: 6; Layout.bottomMargin: 14
        }

        Repeater {
            model: ponte.paginas
            delegate: Rectangle {
                required property string modelData
                required property int index
                readonly property bool aberta: index === menu.atual
                Layout.fillWidth: true
                implicitHeight: 44
                radius: 22
                color: aberta ? cor.pilula : (toque.containsMouse ? cor.mouse : "transparent")
                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    x: 16
                    text: modelData
                    color: aberta ? cor.pilulaTexto : cor.menuTexto
                    font.pixelSize: 16
                    font.bold: aberta
                }
                MouseArea {
                    id: toque
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: ponte.abrirPagina(index)
                }
            }
        }

        Item { Layout.fillHeight: true }
        Text { text: "versão " + ponte.versao; color: cor.menuTexto; opacity: 0.7; font.pixelSize: 13
               font.italic: true; Layout.leftMargin: 8 }
    }
}
