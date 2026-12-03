// Cartão arredondado com título e um formulário de duas colunas (rótulo | campo).
import QtQuick
import QtQuick.Layouts

Rectangle {
    id: cartao
    property var cor: ponte.cores
    property string titulo
    property int numero: 0     // ordem de preenchimento (1 a N); 0 = sem número
    default property alias conteudo: grade.data
    radius: 28
    color: cor.cartao
    implicitHeight: coluna.implicitHeight + 44

    ColumnLayout {
        id: coluna
        anchors.fill: parent
        anchors.margins: 22
        spacing: 14
        RowLayout {
            spacing: 10
            Rectangle {
                visible: cartao.numero > 0
                width: 30; height: 30; radius: 15
                color: cor.numero
                Text {
                    anchors.centerIn: parent
                    text: cartao.numero
                    color: cor.cartao
                    font.pixelSize: 16
                    font.bold: true
                }
            }
            Text {
                text: cartao.titulo
                color: cor.texto
                font.pixelSize: 18
                font.bold: true
            }
        }
        GridLayout {
            id: grade
            Layout.fillWidth: true
            columns: 2
            columnSpacing: 16
            rowSpacing: 10
        }
        Item { Layout.fillHeight: true }
    }
}
