// Ficha da devolução (RRDM, ex-RQ66), página própria. Nove cartões numerados (1 a 9 = ordem de
// preenchimento).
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
    ScrollBar.vertical: BarraRolagem {}

    ColumnLayout {
        id: coluna
        width: pagina.width - 12
        spacing: 16

        // Faixa de cima.
        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: 14
            spacing: 14
            Botao { texto: "‹  Voltar à lista"; onClicado: ficha.voltar() }
            Text {
                text: "RRDM"
                color: cor.numero
                font.pixelSize: 28
                font.bold: true
                Layout.leftMargin: 8
            }
            // Número editável: o programa sugere, a pessoa pode mudar.
            Campo {
                chave: "numero"
                ajuda: ficha.dicas.numero
                implicitWidth: 130
                implicitHeight: 46
                entrada.font.pixelSize: 24
                entrada.font.bold: true
                entrada.color: cor.numero
            }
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

        // Faixa 0: 1 Identificação | 2 Recebimento.
        RowLayout {
            Layout.fillWidth: true
            spacing: 16
            Cartao {
                titulo: "Identificação"
                numero: 1
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredWidth: 1

                Rotulo { text: "Cliente / fornecedor"; Layout.alignment: Qt.AlignRight | Qt.AlignTop
                         Layout.topMargin: 11 }
                CampoSugestoes {
                    chave: "cliente"
                    dica: "Comece a digitar: aparecem os nomes já usados"
                    aviso: ficha.avisoCliente
                    Layout.fillWidth: true
                }
                Rotulo { text: "Tipo de operação" }
                Lista { chave: "operacao"; Layout.fillWidth: true }
                Rotulo { text: "Motivo" }
                ListaComNovo { chave: "motivo"; tipo: "defeito"; Layout.fillWidth: true }
                Rotulo { text: "Tipo do motivo" }
                Escolha { chave: "motivo_tipo"
                          opcoes: [["Qualidade", "Qualidade"], ["Venda", "Venda"]] }
                Rotulo { text: "Produto / código" }
                Campo { chave: "produto"; dica: "Ex.: SB-001, CH-001"; Layout.fillWidth: true }
                Rotulo { text: "Lote MG" }
                Campo { chave: "lote"; dica: "Ex.: MG-20123"; ajuda: ficha.dicas.lote
                        Layout.fillWidth: true }
            }
            Cartao {
                titulo: "Recebimento"
                numero: 2
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredWidth: 1

                Rotulo { text: "Nº da NF do cliente" }
                Campo { chave: "nf"; dica: "NF de devolução do cliente"; Layout.fillWidth: true }
                Rotulo { text: "Recebida em" }
                CampoData { chave: "recebida"; formato: "dd/mm/aaaa"; Layout.fillWidth: true }
                Rotulo { text: "Autorizado por" }
                Campo { chave: "autorizado"; Layout.fillWidth: true }
                Rotulo { text: "Motorista" }
                Campo { chave: "motorista"; Layout.fillWidth: true }
            }
        }

        // Faixa 1: 3 Notas e pesagem | 4 Análise.
        RowLayout {
            Layout.fillWidth: true
            spacing: 16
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
                    RowLayout {
                        spacing: 10
                        Rectangle {
                            width: 30; height: 30; radius: 15; color: cor.numero
                            Text { anchors.centerIn: parent; text: "3"; color: cor.cartao
                                   font.pixelSize: 16; font.bold: true }
                        }
                        Text { text: "Notas e pesagem"; color: cor.texto; font.pixelSize: 18
                               font.bold: true }
                        Item { Layout.fillWidth: true }
                        Botao { visible: ficha.podeEditar; texto: "Mais uma linha"; icone: "add"
                                onClicado: ficha.maisUmaLinha() }
                    }
                    GridLayout {
                        Layout.fillWidth: true
                        Layout.rightMargin: 14
                        columns: 5
                        columnSpacing: 10
                        Repeater {
                            model: ["NF MG", "Vol. / OF", "Bruto (kg)", "Tara (kg)", "Líquido (kg)"]
                            delegate: Text {
                                required property string modelData
                                text: modelData; color: cor.dica; font.pixelSize: 14
                                font.bold: true; Layout.fillWidth: true
                                Layout.preferredWidth: 1
                            }
                        }
                    }
                    // Quatro linhas aparecem; passou disso, a barra de rolagem aparece.
                    Flickable {
                        id: rolagem
                        Layout.fillWidth: true
                        Layout.preferredHeight: Math.min(contentHeight, 4 * 50)
                        contentHeight: linhasGrade.implicitHeight
                        clip: true
                        boundsBehavior: Flickable.StopAtBounds
                        ScrollBar.vertical: BarraRolagem {}
                        GridLayout {
                            id: linhasGrade
                            width: rolagem.width - 14
                            columns: 5
                            columnSpacing: 10
                            rowSpacing: 8
                            Repeater {
                                model: ficha.linhas * 5
                                delegate: Loader {
                                    required property int index
                                    readonly property int linha: Math.floor(index / 5)
                                    readonly property int col: index % 5
                                    Layout.fillWidth: true
                                    Layout.preferredWidth: 1
                                    Layout.minimumWidth: 0
                                    sourceComponent: col === 4 ? liquido : celula
                                    Component {
                                        id: celula
                                        Campo {
                                            chave: "p" + linha + "_"
                                                   + ["nf", "vol", "bruto", "tara"][col]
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
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        Text { text: "Líquido = peso bruto − tara (o programa calcula)."
                               color: cor.dica; font.italic: true; font.pixelSize: 14
                               wrapMode: Text.Wrap; Layout.fillWidth: true
                               Layout.preferredWidth: 1; Layout.minimumWidth: 0 }
                        ColumnLayout {
                            spacing: 2
                            Text { text: "Total bruto: " + ficha.totalBruto; color: cor.texto
                                   font.pixelSize: 16; font.bold: true
                                   Layout.alignment: Qt.AlignRight }
                            Text { text: "Soma do líquido: " + ficha.soma; color: cor.texto
                                   font.pixelSize: 16; font.bold: true
                                   Layout.alignment: Qt.AlignRight }
                        }
                    }
                    Text { visible: ficha.avisos !== ""; text: ficha.avisos; color: cor.avisoTexto
                           font.pixelSize: 15; wrapMode: Text.Wrap; Layout.fillWidth: true
                           Layout.preferredWidth: 1; Layout.minimumWidth: 0 }
                    Item { Layout.fillHeight: true }
                }
            }
            Cartao {
                titulo: "Análise"
                numero: 4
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
        }

        // Faixa 2: 5 Disposição da diretoria | 6 Ações.
        RowLayout {
            Layout.fillWidth: true
            spacing: 16
            Cartao {
                titulo: "Disposição da diretoria"
                numero: 5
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
            Cartao {
                titulo: "Ações"
                numero: 6
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredWidth: 1
                Rotulo { text: "Observações"; Layout.alignment: Qt.AlignRight | Qt.AlignTop
                         Layout.topMargin: 11 }
                Campo { chave: "acoes_obs"; multilinha: true; Layout.fillWidth: true
                        dica: "O que foi feito com o material devolvido" }
                Repeater {
                    model: ficha.lotes
                    delegate: RowLayout {
                        required property int index
                        Layout.columnSpan: 2
                        Layout.fillWidth: true
                        spacing: 16
                        Rotulo { text: "Lote criado " + (index + 1) }
                        Campo { chave: "lote_novo" + index; dica: "Ex.: MG-20456"
                                Layout.fillWidth: true }
                    }
                }
                Botao { visible: ficha.podeEditar; texto: "Adicionar lote criado"; icone: "add"
                        Layout.columnSpan: 2; onClicado: ficha.maisUmLote() }
            }
        }

        // Faixa 3: 7 Faturamento | 8 Comentários do financeiro.
        RowLayout {
            Layout.fillWidth: true
            spacing: 16
            Cartao {
                titulo: "Faturamento"
                numero: 7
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
                numero: 8
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredWidth: 1
                Campo { chave: "financeiro"; multilinha: true; implicitHeight: 160
                        dica: "Comentários do financeiro"
                        Layout.fillWidth: true; Layout.columnSpan: 2 }
            }
        }

        // Faixa 4: 9 PDFs digitalizados (vários; cada um pode ser aberto ou removido).
        Cartao {
            titulo: "PDFs digitalizados"
            numero: 9
            Layout.fillWidth: true
            Repeater {
                model: ficha.listaPdfs
                delegate: RowLayout {
                    required property int index
                    required property var modelData
                    Layout.columnSpan: 2
                    Layout.fillWidth: true
                    spacing: 10
                    Text { text: modelData.nome; color: cor.texto; font.pixelSize: 15
                           elide: Text.ElideMiddle; Layout.fillWidth: true }
                    Botao { texto: "Abrir PDF"; onClicado: ficha.abrirPdf(index) }
                    Botao { visible: ficha.podeEditar; texto: "Remover"; icone: "delete"
                            onClicado: ficha.removerPdf(index) }
                }
            }
            Text { visible: ficha.listaPdfs.length === 0; text: "Nenhum PDF anexado"
                   color: cor.dica; font.italic: true; font.pixelSize: 15
                   Layout.columnSpan: 2 }
            Botao { visible: ficha.podeEditar; texto: "Anexar PDF"; icone: "add"
                    Layout.columnSpan: 2; onClicado: ficha.escolherPdf() }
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
