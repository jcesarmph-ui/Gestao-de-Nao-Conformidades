// Ficha da devolução (RQ66), página dentro da janela. Seis cartões em três faixas:
// Recebimento | Notas e pesagem, Análise | Disposição da diretoria, Faturamento | Financeiro.
// Aqui o nome `ficha` é a devolução (as peças de formulário são as mesmas da ficha da RNC).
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

    // "Responsável" e "Data" lado a lado (Análise, Diretoria e Faturamento).
    component ResponsavelEData: RowLayout {
        property string prefixo
        spacing: 10
        Campo { chave: prefixo + "_resp"; dica: "Nome"; Layout.fillWidth: true
                Layout.preferredWidth: 3 }
        Text { text: "Data"; color: cor.dica; font.pixelSize: 15 }
        CampoData { chave: prefixo + "_data"; formato: "dd/mm/aaaa"; Layout.fillWidth: true
                    Layout.preferredWidth: 2 }
    }

    ColumnLayout {
        id: coluna
        width: pagina.width - 12
        spacing: 16

        // Faixa de cima.
        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: 14
            spacing: 14
            Botao { texto: "‹  Voltar à RNC " + ficha.rncNumero; onClicado: ficha.voltar() }
            Text {
                text: "Devolução " + ficha.numero
                color: cor.numero
                font.pixelSize: 28
                font.bold: true
                Layout.leftMargin: 8
                HoverHandler { id: mouseNumero }
                ToolTip.visible: mouseNumero.hovered
                ToolTip.text: ficha.dicas.numero
                ToolTip.delay: 400
            }
            Etiqueta { visible: ficha.nova; texto: "NOVA"; corFundo: cor.info }
            Etiqueta { visible: !ficha.podeEditar; texto: "SOMENTE CONSULTA"; corFundo: cor.aviso }
            Item { Layout.fillWidth: true }
            Text { text: "Lançado por " + ficha.lancado; color: cor.dica; font.italic: true
                   font.pixelSize: 15 }
            BotaoPrincipal {
                visible: ficha.podeEditar
                texto: "SALVAR"
                cor: pagina.cor
                implicitWidth: 220
                onClicado: ficha.salvar()
            }
        }

        // Faixa 1: Recebimento | Notas e pesagem.
        RowLayout {
            Layout.fillWidth: true
            spacing: 16
            Cartao {
                titulo: "Recebimento"
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredWidth: 1

                Rotulo { text: "RNC" }
                Text { text: ficha.rncNumero; color: cor.texto; font.pixelSize: 16; font.bold: true }
                Rotulo { text: "Cliente" }
                Text { text: ficha.cliente; color: cor.texto; font.pixelSize: 16 }
                Rotulo { text: "Motivo (defeito da RNC)" }
                Text { text: ficha.motivo; color: cor.texto; font.pixelSize: 16 }
                Rotulo { text: "Nº da NF do cliente" }
                Campo { chave: "nf"; dica: "NF de devolução do cliente"; Layout.fillWidth: true }
                Rotulo { text: "Quantidade (kg)" }
                Campo { chave: "quantidade"; dica: "Ex.: 1.500"; Layout.fillWidth: true }
                Rotulo { text: "Recebida em" }
                CampoData { chave: "recebida"; formato: "dd/mm/aaaa"; Layout.fillWidth: true }
                Rotulo { text: "Autorizado por" }
                Campo { chave: "autorizado"; Layout.fillWidth: true }
                Rotulo { text: "Motorista" }
                Campo { chave: "motorista"; Layout.fillWidth: true }
            }
            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredWidth: 1
                radius: 28
                color: cor.cartao
                implicitHeight: pesagem.implicitHeight + 44
                ColumnLayout {
                    id: pesagem
                    anchors.fill: parent
                    anchors.margins: 22
                    spacing: 10
                    Text { text: "Notas e pesagem"; color: cor.texto; font.pixelSize: 18
                           font.bold: true }
                    GridLayout {
                        Layout.fillWidth: true
                        columns: 5
                        columnSpacing: 10
                        rowSpacing: 8
                        Repeater {
                            model: ["NF MG", "Vol. / OF", "Bruto (kg)", "Tara (kg)", "Líquido (kg)"]
                            delegate: Text {
                                required property string modelData
                                text: modelData; color: cor.dica; font.pixelSize: 14
                                font.bold: true; Layout.fillWidth: true
                            }
                        }
                        Repeater {
                            model: 4 * 5
                            delegate: Loader {
                                required property int index
                                readonly property int linha: Math.floor(index / 5)
                                readonly property int col: index % 5
                                Layout.fillWidth: true
                                Layout.preferredWidth: 1
                                sourceComponent: col === 4 ? liquido : celula
                                Component {
                                    id: celula
                                    Campo {
                                        chave: "p" + linha + "_" + ["nf", "vol", "bruto", "tara"][col]
                                    }
                                }
                                Component {
                                    id: liquido
                                    Text {
                                        text: ficha.liquidos[linha] || ""
                                        color: cor.texto; font.pixelSize: 16; font.bold: true
                                        horizontalAlignment: Text.AlignRight
                                        verticalAlignment: Text.AlignVCenter
                                        height: 42; rightPadding: 8
                                    }
                                }
                            }
                        }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        Text { text: "Líquido = peso bruto − tara (o programa calcula)."
                               color: cor.dica; font.italic: true; font.pixelSize: 14 }
                        Item { Layout.fillWidth: true }
                        Text { text: "Soma do líquido: " + ficha.soma; color: cor.texto
                               font.pixelSize: 16; font.bold: true }
                    }
                    Text { visible: ficha.avisos !== ""; text: ficha.avisos; color: cor.avisoTexto
                           font.pixelSize: 15; wrapMode: Text.Wrap; Layout.fillWidth: true }
                    Item { Layout.fillHeight: true }
                }
            }
        }

        // Faixa 2: Análise | Disposição da diretoria.
        RowLayout {
            Layout.fillWidth: true
            spacing: 16
            Cartao {
                titulo: "Análise"
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredWidth: 1
                Rotulo { text: "Análise"; Layout.alignment: Qt.AlignRight | Qt.AlignTop
                         Layout.topMargin: 11 }
                Campo { chave: "analise"; multilinha: true; Layout.fillWidth: true
                        dica: "O que foi visto ao analisar o material devolvido" }
                Rotulo { text: "Responsável" }
                ResponsavelEData { prefixo: "analise"; Layout.fillWidth: true }
            }
            Cartao {
                titulo: "Disposição da diretoria"
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredWidth: 1
                Rotulo { text: "Disposição"; Layout.alignment: Qt.AlignRight | Qt.AlignTop
                         Layout.topMargin: 11 }
                Campo { chave: "diretoria"; multilinha: true; Layout.fillWidth: true
                        dica: "O que a diretoria decidiu fazer com o material" }
                Rotulo { text: "Responsável" }
                ResponsavelEData { prefixo: "diretoria"; Layout.fillWidth: true }
            }
        }

        // Faixa 3: Faturamento | Comentários do financeiro.
        RowLayout {
            Layout.fillWidth: true
            spacing: 16
            Cartao {
                titulo: "Faturamento"
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredWidth: 1
                Repeater {
                    model: ficha.faturamento
                    delegate: Marcar {
                        required property var modelData
                        chave: modelData.chave
                        text: modelData.texto
                        Layout.columnSpan: 2
                    }
                }
                Rotulo { text: "Responsável" }
                ResponsavelEData { prefixo: "fat"; Layout.fillWidth: true }
            }
            Cartao {
                titulo: "Comentários do financeiro"
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredWidth: 1
                Campo { chave: "financeiro"; multilinha: true; implicitHeight: 160
                        dica: "Comentários do financeiro"
                        Layout.fillWidth: true; Layout.columnSpan: 2 }
            }
        }

        Text {
            visible: ficha.erros !== ""
            text: ficha.erros
            color: cor.erro
            font.pixelSize: 16
            font.bold: true
            wrapMode: Text.Wrap
            Layout.fillWidth: true
        }
    }
}
