// Lixeira: o que foi excluído, mais recente primeiro; cada linha com Restaurar e
// Excluir permanentemente (somem no modo consulta).
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: pagina
    property var cor: ponte.cores
    spacing: 16

    readonly property var colunas: [
        {titulo: "Tipo", chave: "nomeTipo", peso: 1.1},
        {titulo: "Nº", chave: "numero", peso: 0.6, negrito: true},
        {titulo: "Cliente / título", chave: "titulo", peso: 2.0},
        {titulo: "Defeito", chave: "defeito", peso: 1.6},
        {titulo: "Excluída em", chave: "quando", peso: 1.1},
        {titulo: "Excluída por", chave: "quem", peso: 0.9}
    ]
    readonly property real somaPesos: colunas.reduce((a, c) => a + c.peso, 0)
    readonly property real larguraBotoes: lixeira.podeEditar ? 400 : 0

    Text {
        Layout.topMargin: 14
        text: "O que foi excluído fica aqui. Restaurar devolve o item à lista; excluir "
              + "permanentemente apaga de vez."
        color: cor.dica; font.pixelSize: 15; font.italic: true
    }
    Text {
        visible: lixeira.erro !== ""
        text: "✖ " + lixeira.erro
        color: cor.erro; font.pixelSize: 15; wrapMode: Text.Wrap
        Layout.fillWidth: true
    }

    Rectangle {
        Layout.fillWidth: true
        Layout.fillHeight: true
        radius: 28
        color: cor.cartao

        Text {
            anchors.centerIn: parent
            visible: lixeira.linhas.length === 0
            text: "A Lixeira está vazia."
            color: cor.dica; font.pixelSize: 16; font.italic: true
        }

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 18
            spacing: 0
            visible: lixeira.linhas.length > 0

            Row {
                id: cabecalho
                Layout.fillWidth: true
                Layout.preferredHeight: 40
                Repeater {
                    model: pagina.colunas
                    delegate: Text {
                        required property var modelData
                        width: (cabecalho.width - pagina.larguraBotoes) * modelData.peso / pagina.somaPesos
                        height: 40
                        leftPadding: 10; rightPadding: 10
                        verticalAlignment: Text.AlignVCenter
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
                model: lixeira.linhas
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ScrollBar {
                    policy: ScrollBar.AsNeeded
                    width: 10
                    background: Item {}
                    contentItem: Rectangle { implicitWidth: 6; radius: 3; color: cor.dica; opacity: 0.5 }
                }
                delegate: Item {
                    id: linha
                    required property var modelData
                    required property int index
                    width: linhas.width
                    height: 56
                    Row {
                        anchors.left: parent.left
                        anchors.verticalCenter: parent.verticalCenter
                        Repeater {
                            model: pagina.colunas
                            delegate: Text {
                                required property var modelData
                                width: (linha.width - pagina.larguraBotoes) * modelData.peso / pagina.somaPesos
                                leftPadding: 10; rightPadding: 10
                                text: linha.modelData[modelData.chave]
                                color: cor.texto; font.pixelSize: 15
                                font.bold: !!modelData.negrito; elide: Text.ElideRight
                            }
                        }
                    }
                    Row {
                        anchors.right: parent.right
                        anchors.rightMargin: 6
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 10
                        visible: lixeira.podeEditar
                        Botao { texto: "Restaurar"; icone: "restore_from_trash"; cor: pagina.cor
                                onClicado: lixeira.restaurar(linha.index) }
                        Botao { texto: "Excluir permanentemente"; icone: "delete"; cor: pagina.cor
                                onClicado: lixeira.apagar(linha.index) }
                    }
                    Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1
                                color: cor.linha }
                }
            }
        }
    }
}
