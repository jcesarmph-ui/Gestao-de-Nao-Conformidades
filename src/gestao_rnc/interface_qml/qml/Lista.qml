// Lista de opções (ex.: Origem). Seta moderna "expand_more" na cor do título, sem a caixinha
// do Windows; a lista que abre segue o tema. A roda do mouse não muda a opção (padrão do usuário).
import QtQuick
import QtQuick.Controls

ComboBox {
    id: lista
    property var cor: ponte.cores
    property string chave
    property string ajuda
    property string grupo: chave   // de onde vêm as opções (ex.: as 8 linhas do D6 usam "tipo")
    readonly property var itens: [{ valor: "", texto: "— escolha —" }].concat(ficha.opcoes[grupo])

    model: itens
    textRole: "texto"
    valueRole: "valor"
    enabled: ficha.podeEditar
    implicitHeight: 42
    wheelEnabled: false
    font.pixelSize: 16

    function recarregar() {
        const valor = ficha.campos[chave] || ""
        currentIndex = Math.max(0, itens.findIndex(i => i.valor === valor))
    }
    Component.onCompleted: recarregar()
    Connections {
        target: ficha
        function onCarregou() { lista.recarregar() }
        function onOpcoesMudaram() { Qt.callLater(lista.recarregar) }
    }
    onActivated: ficha.definir(chave, currentValue)

    background: Rectangle {
        radius: 12
        color: !lista.enabled ? "transparent" : (lista.hovered ? cor.mouse : cor.campo)
        border.color: lista.activeFocus ? cor.numero : (lista.enabled ? "transparent" : cor.linha)
    }
    contentItem: Text {
        leftPadding: 14
        rightPadding: 40
        text: lista.displayText
        color: lista.currentIndex === 0 ? cor.dica : cor.texto
        font.pixelSize: 16
        font.italic: lista.currentIndex === 0
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }
    indicator: Image {
        visible: lista.enabled
        x: lista.width - width - 12
        y: (lista.height - height) / 2
        width: 24
        height: 24
        sourceSize: Qt.size(48, 48)
        source: ponte.icone("expand_more", cor.texto)
    }
    delegate: ItemDelegate {
        required property var modelData
        required property int index
        width: lista.width - 12
        highlighted: lista.highlightedIndex === index
        contentItem: Text {
            text: modelData.texto
            font.pixelSize: 16
            color: index === 0 ? cor.dica : cor.texto
            elide: Text.ElideRight
            verticalAlignment: Text.AlignVCenter
        }
        background: Rectangle { color: highlighted ? cor.mouse : "transparent"; radius: 8 }
    }
    popup: Popup {
        y: lista.height + 4
        width: lista.width
        implicitHeight: Math.min(contentItem.implicitHeight + 12, 420)
        padding: 6
        contentItem: ListView {
            clip: true
            implicitHeight: contentHeight
            model: lista.popup.visible ? lista.delegateModel : null
            ScrollIndicator.vertical: ScrollIndicator {}
        }
        background: Rectangle { color: cor.cartao; radius: 12; border.color: cor.linha }
    }
    HoverHandler { id: mouse }
    ToolTip.visible: mouse.hovered && lista.ajuda !== "" && !lista.popup.visible
    ToolTip.text: lista.ajuda
    ToolTip.delay: 600
}
