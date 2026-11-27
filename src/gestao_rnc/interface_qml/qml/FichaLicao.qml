// Ficha da lição aprendida, página dentro da janela. Um cartão com o formulário; o que
// aprendemos fica em destaque. Aqui o nome `ficha` é a lição.
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Flickable {
    id: pagina
    property var cor: ponte.cores
    contentHeight: coluna.implicitHeight + 20
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: ScrollBar {
        policy: ScrollBar.AsNeeded
        width: 10
        background: Item {}
        contentItem: Rectangle { implicitWidth: 6; radius: 3; color: cor.dica; opacity: 0.5 }
    }

    ColumnLayout {
        id: coluna
        width: pagina.width - 12
        spacing: 16

        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: 14
            spacing: 14
            Botao { texto: "‹  Voltar"; onClicado: ficha.voltar() }
            Text { text: "Lição aprendida"; color: cor.numero; font.pixelSize: 28
                   font.bold: true; Layout.leftMargin: 8 }
            Etiqueta { visible: ficha.nova; texto: "NOVA"; corFundo: cor.info }
            Etiqueta { visible: !ficha.podeEditar; texto: "SOMENTE CONSULTA"; corFundo: cor.aviso }
            Item { Layout.fillWidth: true }
            Text { text: "Lançado por " + ficha.lancado; color: cor.dica; font.italic: true
                   font.pixelSize: 15 }
            Botao {
                visible: ficha.podeEditar && !ficha.nova
                texto: "Mandar para a Lixeira"
                icone: "delete"
                onClicado: ficha.excluir()
            }
            BotaoPrincipal {
                visible: ficha.podeEditar
                texto: "SALVAR"
                cor: pagina.cor
                implicitWidth: 220
                onClicado: ficha.salvar()
            }
        }
        Text { text: ficha.dicas.ajuda; color: cor.dica; font.pixelSize: 15; font.italic: true
               wrapMode: Text.Wrap; Layout.fillWidth: true }

        Cartao {
            titulo: "Lição"
            Layout.fillWidth: true

            Rotulo { text: "Título" }
            Campo { chave: "titulo"; dica: "Em poucas palavras (ex.: Sobras oxidam sem FIFO)"
                    Layout.fillWidth: true }
            Rotulo { text: "Defeito" }
            Lista { chave: "defeito"; Layout.preferredWidth: 480 }
            Rotulo { text: "Data" }
            CampoData { chave: "data"; formato: "dd/mm/aaaa"; Layout.preferredWidth: 320 }
            Rotulo { text: "Ação corretiva" }
            Text { text: ficha.origem; color: cor.dica; font.pixelSize: 15; font.italic: true }
            Rotulo { text: "O que aconteceu"; Layout.alignment: Qt.AlignRight | Qt.AlignTop
                     Layout.topMargin: 11 }
            Campo { chave: "aconteceu"; multilinha: true; Layout.fillWidth: true
                    dica: "O que aconteceu (o problema, com fatos)" }
            Rotulo { text: "Causa"; Layout.alignment: Qt.AlignRight | Qt.AlignTop
                     Layout.topMargin: 11 }
            Campo { chave: "causa"; multilinha: true; Layout.fillWidth: true
                    dica: "Por que aconteceu (a causa raiz)" }
            Rotulo { text: "O que aprendemos"; color: cor.numero; font.bold: true
                     Layout.alignment: Qt.AlignRight | Qt.AlignTop; Layout.topMargin: 11 }
            Campo { chave: "aprendizado"; multilinha: true; implicitHeight: 130
                    Layout.fillWidth: true
                    dica: "A regra que todos devem saber (ex.: sobra parada mais de 60 dias precisa ser inspecionada antes de vender)" }
            Rotulo { text: "O que mudou"; Layout.alignment: Qt.AlignRight | Qt.AlignTop
                     Layout.topMargin: 11 }
            Campo { chave: "mudou"; multilinha: true; Layout.fillWidth: true
                    dica: "O que mudou no jeito de trabalhar (documentos, treinamento, dispositivos)" }
        }

        Text { visible: ficha.erros !== ""; text: ficha.erros; color: cor.erro
               font.pixelSize: 16; font.bold: true; wrapMode: Text.Wrap; Layout.fillWidth: true }
        Text { visible: ficha.pendentes !== ""; text: ficha.pendentes; color: cor.avisoTexto
               font.pixelSize: 15; wrapMode: Text.Wrap; Layout.fillWidth: true }
    }
}
