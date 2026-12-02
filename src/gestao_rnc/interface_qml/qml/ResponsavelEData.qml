// "Nome" e "Data" lado a lado (detector, análise, orientação, aprovação, diretoria…).
// `prefixo` dá as chaves: <prefixo>_resp e <prefixo>_data (ou as duas chaves, se informadas).
import QtQuick
import QtQuick.Layouts

RowLayout {
    id: linha
    property var cor: ponte.cores
    property string prefixo
    property string chaveNome: prefixo + "_resp"
    property string chaveData: prefixo + "_data"
    property string dicaNome: "Nome"
    spacing: 10
    Campo { chave: linha.chaveNome; dica: linha.dicaNome; Layout.fillWidth: true
            Layout.preferredWidth: 3 }
    Text { text: "Data"; color: cor.dica; font.pixelSize: 15 }
    CampoData { chave: linha.chaveData; formato: "dd/mm/aaaa"; Layout.fillWidth: true
                Layout.minimumWidth: 168
                Layout.preferredWidth: 2 }
}
