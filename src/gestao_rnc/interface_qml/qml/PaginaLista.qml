// Página de lista (RNCs, Ações, Lições): pesquisa, contagem e botão NOVO em cima; a lista
// num cartão arredondado. As colunas vêm de `lista.colunas` (pagina_rncs.py).
// A linha inteira é clicável (clareia com o mouse, mãozinha) e sempre abre a ficha.
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: pagina
    property var cor: ponte.cores
    spacing: 16

    readonly property var colunas: lista.colunas
    readonly property real somaPesos: colunas.reduce((a, c) => a + c.peso, 0)

    // Faixa de cima.
    RowLayout {
        Layout.fillWidth: true
        Layout.topMargin: 14
        spacing: 14
        Rectangle {   // campo de pesquisa em pílula
            Layout.preferredWidth: 520
            implicitHeight: 48
            radius: 24
            color: cor.cartao
            border.color: campo.activeFocus ? cor.numero : "transparent"
            Image {
                id: lupa
                anchors.left: parent.left; anchors.leftMargin: 18
                anchors.verticalCenter: parent.verticalCenter
                width: 22; height: 22; sourceSize: Qt.size(44, 44)
                source: ponte.icone("search", cor.dica)
            }
            TextInput {
                id: campo
                anchors.left: lupa.right; anchors.leftMargin: 10
                anchors.right: parent.right; anchors.rightMargin: 18
                anchors.verticalCenter: parent.verticalCenter
                color: cor.texto; font.pixelSize: 16; clip: true
                selectByMouse: true
                selectionColor: cor.numero; selectedTextColor: cor.pilulaTexto
                onTextChanged: lista.pesquisar(text)
                Text {
                    visible: !campo.text
                    text: lista.textoPesquisa
                    color: cor.dica; font.pixelSize: 16; font.italic: true
                }
            }
        }
        Text { text: lista.contagem; color: cor.dica; font.pixelSize: 15; font.italic: true }
        Item { Layout.fillWidth: true }
        BotaoPrincipal {
            texto: lista.botaoNovo; cor: pagina.cor
            visible: lista.podeEditar
            onClicado: lista.abrir(0)
        }
    }

    Text {
        visible: lista.dica !== ""
        text: lista.dica
        color: cor.dica; font.pixelSize: 15; font.italic: true; wrapMode: Text.Wrap
        Layout.fillWidth: true
    }

    // A lista.
    Rectangle {
        Layout.fillWidth: true
        Layout.fillHeight: true
        radius: 28
        color: cor.cartao

        Text {
            anchors.centerIn: parent
            visible: lista.vazia
            text: lista.textoVazio
            color: cor.dica; font.pixelSize: 16; font.italic: true
        }

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 18
            spacing: 0
            visible: !lista.vazia

            // Cabeçalho.
            Row {
                id: cabecalho
                Layout.fillWidth: true
                Layout.preferredHeight: 40
                Repeater {
                    model: pagina.colunas
                    delegate: Text {
                        required property var modelData
                        width: (cabecalho.width) * modelData.peso / pagina.somaPesos
                        height: 40
                        leftPadding: 10; rightPadding: 10
                        verticalAlignment: Text.AlignVCenter
                        horizontalAlignment: modelData.direita ? Text.AlignRight : Text.AlignLeft
                        text: modelData.titulo; color: cor.dica
                        font.pixelSize: 14; font.bold: true; elide: Text.ElideRight
                    }
                }
            }
            Rectangle { Layout.fillWidth: true; height: 1; color: cor.linha }

            ListView {
                id: linhas
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                model: lista.linhas
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ScrollBar {   // fina e arredondada, na cor do tema
                    policy: ScrollBar.AsNeeded
                    width: 10
                    background: Item {}
                    contentItem: Rectangle {
                        implicitWidth: 6; radius: 3
                        color: cor.dica
                        opacity: parent.pressed ? 0.9 : (parent.hovered ? 0.7 : 0.45)
                    }
                }

                delegate: Rectangle {
                    id: linha
                    required property var modelData
                    width: linhas.width
                    height: 44
                    radius: 12
                    color: toque.containsMouse ? cor.mouse : "transparent"

                    Row {
                        anchors.fill: parent
                        Repeater {
                            model: pagina.colunas
                            delegate: Item {
                                required property var modelData
                                readonly property string valor: linha.modelData[modelData.chave]
                                width: linha.width * modelData.peso / pagina.somaPesos
                                height: linha.height
                                Text {
                                    visible: !modelData.etiqueta
                                    anchors.fill: parent
                                    leftPadding: 10; rightPadding: 10
                                    verticalAlignment: Text.AlignVCenter
                                    horizontalAlignment: modelData.direita ? Text.AlignRight
                                                                           : Text.AlignLeft
                                    text: parent.valor; color: cor.texto
                                    font.pixelSize: 15; font.bold: !!modelData.negrito
                                    elide: Text.ElideRight
                                }
                                Etiqueta {
                                    visible: !!modelData.etiqueta && parent.valor !== ""
                                    anchors.left: parent.left; anchors.leftMargin: 10
                                    anchors.verticalCenter: parent.verticalCenter
                                    texto: parent.valor
                                    corFundo: modelData.etiqueta ? cor[modelData.etiqueta]
                                                                 : "transparent"
                                }
                            }
                        }
                    }
                    Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1
                                color: cor.linha; visible: !toque.containsMouse }
                    MouseArea {
                        id: toque
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: lista.abrir(linha.modelData.id)
                    }
                }
            }
        }
    }
}
