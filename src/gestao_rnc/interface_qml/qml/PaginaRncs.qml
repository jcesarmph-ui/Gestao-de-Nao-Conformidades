// Página RNCs: pesquisa, contagem e NOVA RNC em cima; a lista num cartão arredondado.
// A linha inteira é clicável (clareia com o mouse, mãozinha) e sempre abre a ficha.
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: pagina
    property var cor: ponte.cores
    spacing: 16

    // Colunas: peso da largura (divide o espaço que sobra) e alinhamento.
    readonly property var colunas: [
        { titulo: "Nº", chave: "numero", peso: 0.6, negrito: true },
        { titulo: "Chegada", chave: "chegada", peso: 1.15 },
        { titulo: "Cliente / fornecedor", chave: "cliente", peso: 1.6 },
        { titulo: "Lote MG", chave: "lote", peso: 0.7 },
        { titulo: "Quantidade (kg)", chave: "kg", peso: 1.15, direita: true },
        { titulo: "Defeito", chave: "defeito", peso: 1.75 },
        { titulo: "Origem", chave: "origem", peso: 1.2 },
        { titulo: "Detectado por", chave: "detectado", peso: 1.05 },
        { titulo: "Disposição", chave: "disposicao", peso: 1.15 },
        { titulo: "Devolução", chave: "devolucao", peso: 0.95, etiqueta: "dica" },
        { titulo: "Ação corretiva", chave: "acao", peso: 0.95, etiqueta: "info" }
    ]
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
                    text: "Pesquisar nº, cliente, lote, NF, OF, defeito, RRDM, AC"
                    color: cor.dica; font.pixelSize: 16; font.italic: true
                }
            }
        }
        Text { text: lista.contagem; color: cor.dica; font.pixelSize: 15; font.italic: true }
        Item { Layout.fillWidth: true }
        BotaoPrincipal {
            texto: "NOVA RNC"; cor: pagina.cor
            visible: lista.podeEditar
            onClicado: lista.abrir(0)
        }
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
            text: "Nenhuma RNC ainda. Clique em NOVA RNC para lançar a primeira."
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
