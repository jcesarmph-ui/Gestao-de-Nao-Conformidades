// Painel: cartões no topo; embaixo, últimas RNCs e o Pareto do ano (mesma altura).
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: painel
    property var cor: ponte.cores
    spacing: 20

    // Faixa 1: cartões do mesmo tamanho.
    RowLayout {
        Layout.fillWidth: true
        spacing: 16
        Repeater {
            model: ponte.cartoes
            delegate: Rectangle {
                required property var modelData
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                implicitHeight: 116
                radius: 28
                color: cor.cartao
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 20
                    spacing: 2
                    Text { text: modelData.valor; color: cor.numero
                           font.pixelSize: 38; font.bold: true }
                    Text { text: modelData.nome; color: cor.dica; font.pixelSize: 15 }
                }
                HoverHandler { id: mouse }
                ToolTip.visible: mouse.hovered
                ToolTip.text: modelData.dica
                ToolTip.delay: 400
            }
        }
    }

    // Faixa 2: últimas RNCs e Pareto.
    RowLayout {
        Layout.fillWidth: true
        Layout.fillHeight: true
        spacing: 16

        Rectangle {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.preferredWidth: 3
            radius: 28
            color: cor.cartao
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 22
                spacing: 0
                Text { text: "Últimas RNCs"; color: cor.texto; font.pixelSize: 18; font.bold: true
                       Layout.bottomMargin: 10 }
                Text {
                    visible: ponte.ultimas.length === 0
                    text: "Nenhuma RNC lançada ainda. Use o botão NOVA RNC."
                    color: cor.dica; font.italic: true; font.pixelSize: 15
                }
                Repeater {
                    model: ponte.ultimas
                    delegate: Rectangle {
                        required property var modelData
                        Layout.fillWidth: true
                        implicitHeight: 46
                        color: "transparent"
                        Rectangle { anchors.bottom: parent.bottom; width: parent.width
                                    height: 1; color: cor.linha }
                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 6
                            spacing: 16
                            Text { text: modelData.numero; color: cor.texto; font.bold: true; font.pixelSize: 16
                                   Layout.preferredWidth: 70 }
                            Text { text: modelData.cliente; color: cor.texto; font.pixelSize: 16; elide: Text.ElideRight
                                   Layout.preferredWidth: 260; Layout.fillWidth: true }
                            Text { text: modelData.defeito; color: cor.texto; font.pixelSize: 16; elide: Text.ElideRight
                                   Layout.preferredWidth: 220; Layout.fillWidth: true }
                            Item {   // largura fixa: as colunas não "pulam"
                                Layout.preferredWidth: 100; implicitHeight: 24
                                Etiqueta { anchors.right: parent.right; texto: "Devolução"
                                           corFundo: cor.dica; visible: modelData.devolucao }
                            }
                            Item {
                                Layout.preferredWidth: 150; implicitHeight: 24
                                Etiqueta { anchors.right: parent.right; texto: modelData.etiqueta
                                           corFundo: cor[modelData.cor] }
                            }
                        }
                    }
                }
                Item { Layout.fillHeight: true }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.preferredWidth: 2
            radius: 28
            color: cor.cartao
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 22
                spacing: 12
                Text { text: "Pareto dos defeitos (" + ponte.anoAtual + ")"; color: cor.texto
                       font.pixelSize: 18; font.bold: true }
                Text {
                    visible: ponte.pareto.length === 0
                    text: "Ainda sem RNCs com defeito neste ano."
                    color: cor.dica; font.italic: true; font.pixelSize: 15
                }
                Repeater {
                    model: ponte.pareto
                    delegate: RowLayout {
                        required property var modelData
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        Layout.maximumHeight: 64
                        spacing: 12
                        Text { text: modelData.nome; color: cor.texto; font.pixelSize: 15; elide: Text.ElideRight
                               Layout.preferredWidth: 170 }
                        Item {
                            Layout.fillWidth: true
                            implicitHeight: 24
                            Rectangle {
                                anchors.verticalCenter: parent.verticalCenter
                                height: 26; radius: 8; color: cor.numero
                                width: Math.max(12, (parent.width - 40) * modelData.fracao)
                            }
                            Text {
                                x: Math.max(12, (parent.width - 40) * modelData.fracao) + 8
                                anchors.verticalCenter: parent.verticalCenter
                                text: modelData.quantidade; color: cor.texto; font.bold: true; font.pixelSize: 15
                            }
                        }
                    }
                }
                Item { Layout.fillHeight: true }
                Text { text: "Mais detalhes na página Indicadores."; color: cor.dica
                       font.italic: true; font.pixelSize: 14 }
            }
        }
    }
}
