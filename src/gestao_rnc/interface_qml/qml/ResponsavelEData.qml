// "Nome" (linha larga, inteira) e "Data" embaixo (detector, análise, orientação, aprovação…).
// `prefixo` dá as chaves: <prefixo>_resp e <prefixo>_data (ou as duas chaves, se informadas).
import QtQuick
import QtQuick.Layouts

ColumnLayout {
    id: linha
    property var cor: ponte.cores
    property string prefixo
    property string chaveNome: prefixo + "_resp"
    property string chaveData: prefixo + "_data"
    property string dicaNome: "Nome"
    spacing: 8
    Campo { chave: linha.chaveNome; dica: linha.dicaNome; Layout.fillWidth: true
            Layout.minimumWidth: 0 }
    RowLayout {
        spacing: 10
        Text { text: "Data"; color: cor.dica; font.pixelSize: 15 }
        CampoData { chave: linha.chaveData; formato: "dd/mm/aaaa"; Layout.minimumWidth: 168
                    Layout.preferredWidth: 200 }
        Item { Layout.fillWidth: true }
    }
}
