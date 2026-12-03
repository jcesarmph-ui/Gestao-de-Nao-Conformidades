// Campo de texto do formulário (uma linha ou várias). Lê o valor de `ficha.campos[chave]` quando
// a ficha é aberta e avisa cada mudança com `ficha.definir(chave, texto)`.
import QtQuick
import QtQuick.Controls

Rectangle {
    id: campo
    property var cor: ponte.cores
    property string chave
    property string dica          // texto cinza dentro do campo quando vazio
    property string ajuda         // dica do mouse
    property bool multilinha: false
    property bool somenteLeitura: !ficha.podeEditar
    property alias texto: entrada.text
    property alias entrada: entrada
    property bool carregando: false
    signal editado(string texto)

    implicitHeight: multilinha ? 96 : 42
    radius: 12
    color: somenteLeitura ? "transparent" : cor.campo
    border.color: entrada.activeFocus ? cor.numero : (somenteLeitura ? cor.linha : "transparent")
    border.width: 1

    function recarregar() {
        carregando = true
        entrada.text = ficha.campos[chave] || ""
        carregando = false
    }
    Component.onCompleted: recarregar()
    Connections {
        target: ficha
        function onCarregou() { campo.recarregar() }
    }

    // Clicar em QUALQUER ponto da caixa (inclusive nas margens e abaixo da primeira linha) põe o
    // cursor no campo: antes só o miolo do texto aceitava o clique e precisava clicar de novo.
    MouseArea {
        anchors.fill: parent
        enabled: !campo.somenteLeitura
        cursorShape: Qt.IBeamCursor
        acceptedButtons: Qt.LeftButton
        onPressed: (evento) => {
            entrada.forceActiveFocus()
            entrada.cursorPosition = entrada.length
            evento.accepted = true
        }
    }
    TextEdit {
        id: entrada
        anchors.fill: parent
        anchors.margins: 10
        anchors.leftMargin: 14
        verticalAlignment: campo.multilinha ? TextEdit.AlignTop : TextEdit.AlignVCenter
        wrapMode: campo.multilinha ? TextEdit.Wrap : TextEdit.NoWrap
        color: cor.texto
        font.pixelSize: 16
        font.family: "Segoe UI"
        selectByMouse: true
        readOnly: campo.somenteLeitura
        selectionColor: cor.numero
        selectedTextColor: cor.pilulaTexto
        clip: true
        activeFocusOnTab: true
        Keys.onTabPressed: (evento) => {
            nextItemInFocusChain().forceActiveFocus()
            evento.accepted = true
        }
        Keys.onReturnPressed: (evento) => { evento.accepted = !campo.multilinha }
        onTextChanged: {
            if (campo.carregando)
                return
            ficha.definir(campo.chave, text)
            campo.editado(text)
        }
        Text {
            visible: !entrada.text && !campo.somenteLeitura
            text: campo.dica
            color: cor.dica
            font.pixelSize: 16
            font.italic: true
        }
    }
    HoverHandler { id: mouse }
    ToolTip.visible: mouse.hovered && campo.ajuda !== ""
    ToolTip.text: campo.ajuda
    ToolTip.delay: 600
}
