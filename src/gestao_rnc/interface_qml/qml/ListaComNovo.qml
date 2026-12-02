// Lista de opções com o botão "Novo": abre uma janelinha para criar um código de defeito
// (o programa sugere a família e mostra o código, ex.: SUP-06) ou uma disposição nova.
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

RowLayout {
    id: raiz
    property var cor: ponte.cores
    property string chave
    property string ajuda
    property string grupo: chave
    property string tipo: "defeito"      // "defeito" ou "disposicao"
    property string rotuloNovo: "Novo"
    spacing: 8

    Lista { id: lista; chave: raiz.chave; grupo: raiz.grupo; ajuda: raiz.ajuda
            Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.minimumWidth: 150 }
    Botao {
        visible: ficha.podeEditar
        texto: raiz.rotuloNovo
        icone: "add"
        onClicado: {
            codigos.limparErro()
            nome.text = ""
            familia.escolhidaPelaPessoa = false
            familia.currentIndex = -1
            janela.open()
            nome.forceActiveFocus()
        }
    }

    Popup {
        id: janela
        parent: Overlay.overlay
        anchors.centerIn: parent
        modal: true
        width: 460
        padding: 22
        closePolicy: Popup.CloseOnEscape
        background: Rectangle { color: cor.cartao; radius: 20; border.color: cor.linha }
        Overlay.modal: Rectangle { color: "#88000000" }

        readonly property string sigla: familia.currentIndex >= 0
            ? codigos.familias[familia.currentIndex].sigla : ""
        readonly property string codigoPrevisto: sigla ? codigos.proximoCodigo(sigla) : ""

        contentItem: ColumnLayout {
            spacing: 12
            Text {
                text: raiz.tipo === "defeito" ? "Novo código de defeito / motivo"
                                              : "Nova disposição"
                color: cor.texto; font.pixelSize: 18; font.bold: true
            }
            Text { text: "Nome"; color: cor.dica; font.pixelSize: 15 }
            Rectangle {
                Layout.fillWidth: true
                implicitHeight: 42
                radius: 12
                color: cor.campo
                border.color: nome.activeFocus ? cor.numero : "transparent"
                TextInput {
                    id: nome
                    anchors.fill: parent
                    anchors.leftMargin: 14
                    anchors.rightMargin: 14
                    verticalAlignment: TextInput.AlignVCenter
                    color: cor.texto
                    font.pixelSize: 16
                    clip: true
                    selectByMouse: true
                    onTextChanged: {
                        if (raiz.tipo !== "defeito" || familia.escolhidaPelaPessoa)
                            return
                        const sigla = codigos.sugerirFamilia(text)
                        familia.currentIndex = codigos.familias.findIndex(f => f.sigla === sigla)
                    }
                    Keys.onReturnPressed: criar.clicado()
                    Text {
                        visible: !nome.text
                        text: raiz.tipo === "defeito" ? "Ex.: Risco profundo na superfície"
                                                      : "Ex.: Reprocessar no corte"
                        color: cor.dica; font.italic: true; font.pixelSize: 16
                    }
                }
            }
            Text { visible: raiz.tipo === "defeito"; text: "Família"; color: cor.dica
                   font.pixelSize: 15 }
            ComboBox {
                id: familia
                visible: raiz.tipo === "defeito"
                property bool escolhidaPelaPessoa: false
                Layout.fillWidth: true
                implicitHeight: 42
                model: codigos.familias
                textRole: "texto"
                currentIndex: -1
                displayText: currentIndex < 0 ? "— escolha a família —" : currentText
                wheelEnabled: false
                font.pixelSize: 16
                onActivated: escolhidaPelaPessoa = true
                background: Rectangle { radius: 12; color: familia.hovered ? cor.mouse : cor.campo }
                contentItem: Text {
                    leftPadding: 14
                    text: familia.displayText
                    color: familia.currentIndex < 0 ? cor.dica : cor.texto
                    font.pixelSize: 16
                    verticalAlignment: Text.AlignVCenter
                }
                indicator: Image {
                    x: familia.width - width - 12
                    y: (familia.height - height) / 2
                    width: 24
                    height: 24
                    sourceSize: Qt.size(48, 48)
                    source: ponte.icone("expand_more", cor.texto)
                }
                delegate: ItemDelegate {
                    required property var modelData
                    required property int index
                    width: familia.width
                    highlighted: familia.highlightedIndex === index
                    contentItem: Text { text: modelData.texto; color: cor.texto
                                        font.pixelSize: 16 }
                    background: Rectangle { color: highlighted ? cor.mouse : "transparent"
                                            radius: 8 }
                }
                popup: Popup {
                    y: familia.height + 4
                    width: familia.width
                    implicitHeight: contentItem.implicitHeight + 12
                    padding: 6
                    contentItem: ListView {
                        clip: true
                        implicitHeight: contentHeight
                        model: familia.popup.visible ? familia.delegateModel : null
                    }
                    background: Rectangle { color: cor.cartao; radius: 12
                                            border.color: cor.linha }
                }
            }
            Text {
                visible: raiz.tipo === "defeito" && janela.codigoPrevisto !== ""
                text: "Código que será criado: " + janela.codigoPrevisto
                color: cor.numero; font.pixelSize: 16; font.bold: true
            }
            Text {
                visible: codigos.erro !== ""
                text: "✖ " + codigos.erro
                color: cor.erro; font.pixelSize: 15; wrapMode: Text.Wrap
                Layout.fillWidth: true
            }
            RowLayout {
                Layout.topMargin: 6
                spacing: 10
                Item { Layout.fillWidth: true }
                Botao { texto: "Cancelar"; onClicado: janela.close() }
                Botao {
                    id: criar
                    texto: "Criar"
                    onClicado: {
                        const novo = raiz.tipo === "defeito"
                            ? codigos.criarDefeito(janela.sigla, nome.text)
                            : codigos.criarDisposicao(nome.text)
                        if (novo === "")
                            return
                        ficha.definir(raiz.chave, novo)
                        lista.recarregar()
                        janela.close()
                    }
                }
            }
        }
    }
}
