// Cartão arredondado com título e um formulário de duas colunas (rótulo | campo).
import QtQuick
import QtQuick.Layouts

Rectangle {
    id: cartao
    property var cor: ponte.cores
    property string titulo
    default property alias conteudo: grade.data
    radius: 28
    color: cor.cartao
    implicitHeight: coluna.implicitHeight + 44

    ColumnLayout {
        id: coluna
        anchors.fill: parent
        anchors.margins: 22
        spacing: 14
        Text {
            text: cartao.titulo
            color: cor.texto
            font.pixelSize: 18
            font.bold: true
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
