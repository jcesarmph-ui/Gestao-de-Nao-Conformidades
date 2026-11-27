// Campo com sugestões, igual à pesquisa do Google (padrão do usuário): enquanto digita, mostra
// os nomes já usados que têm o texto em qualquer parte; clicar escreve do jeito certo.
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: raiz
    property var cor: ponte.cores
    property string chave
    property string dica
    property string aviso: ""
    spacing: 4

    Campo {
        id: campo
        chave: raiz.chave
        dica: raiz.dica
        Layout.fillWidth: true
        onEditado: (texto) => {
            if (!campo.entrada.activeFocus)
                return
            const nomes = ficha.sugestoes(texto)
            lista.model = nomes
            if (nomes.length > 0 && !(nomes.length === 1 && nomes[0] === texto))
                popup.open()
            else
                popup.close()
        }
    }
    Text {
        visible: raiz.aviso !== ""
        text: raiz.aviso
        color: cor.avisoTexto
        wrapMode: Text.Wrap
        font.pixelSize: 14
        Layout.fillWidth: true
    }
    Popup {
        id: popup
        y: campo.height + 4
        width: campo.width
        padding: 6
        closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutsideParent
        background: Rectangle { color: cor.cartao; radius: 12; border.color: cor.linha }
        contentItem: ListView {
            id: lista
            implicitHeight: Math.min(contentHeight, 360)
            clip: true
            delegate: Rectangle {
                required property string modelData
                width: lista.width
                height: 38
                radius: 8
                color: area.containsMouse ? cor.mouse : "transparent"
                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    x: 12
                    text: modelData
                    color: cor.texto
                    font.pixelSize: 16
                }
                MouseArea {
                    id: area
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: {
                        campo.texto = modelData
                        popup.close()
                    }
                }
            }
        }
    }
}
