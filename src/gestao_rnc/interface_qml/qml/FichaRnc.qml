// Ficha da RNC (página dentro da janela). Em cima: voltar, número, Lixeira e SALVAR. Embaixo,
// seis cartões em três faixas (mesma altura e largura em cada faixa): Identificação | Material,
// Problema | Decisão e Aprovação após retrabalho | Ação corretiva e PDF. Erros em vermelho e o que falta em amarelo, entre as faixas e os botões.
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
                text: "RNC"
                color: cor.numero
                font.pixelSize: 28
                font.bold: true
                Layout.leftMargin: 8
            }
            // Número editável (pedido de 2026-12-02): o programa sugere, a pessoa pode mudar.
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

        // Faixa 1: Identificação | Material.
        RowLayout {
            Layout.fillWidth: true
            spacing: 16
            Cartao {
                titulo: "Identificação"
                numero: 1
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredWidth: 1

                Rotulo { text: "Chegada / abertura" }
                CampoData { chave: "chegada"; Layout.fillWidth: true }
                Rotulo { text: "Cliente parado?" }
                Marcar { chave: "parado"; text: "Sim, o cliente está parado esperando"
                         ajuda: ficha.dicas.parado }
                Rotulo { text: "Nº da NF" }
                Campo { chave: "nf"; dica: "Nota fiscal (se houver)"; Layout.fillWidth: true }
                Rotulo { text: "Nº da OF" }
                Campo { chave: "of"; dica: "Ordem de fabricação (se houver)"
                        Layout.fillWidth: true }
                Rotulo { text: "Prazo para avaliar" }
                Text {
                    text: ficha.prazo
                    color: cor.texto
                    font.pixelSize: 16
                    font.bold: true
                    HoverHandler { id: mousePrazo }
                    ToolTip.visible: mousePrazo.hovered
                    ToolTip.text: ficha.dicas.prazo
                    ToolTip.delay: 400
                }
                Rotulo { text: "Lançado por" }
                Text { text: ficha.lancado; color: cor.dica; font.pixelSize: 15
                       font.italic: true }
            }
            Cartao {
                titulo: "Material"
                numero: 2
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
                Lista { chave: "operacao"; ajuda: ficha.dicas.operacao; Layout.fillWidth: true }
                Rotulo { text: "Produto / código" }
                Campo { chave: "produto"; dica: "Ex.: SB-001, CH-001"; Layout.fillWidth: true }
                Rotulo { text: "Lote MG" }
                Campo { chave: "lote"; dica: "Ex.: MG-20123"; ajuda: ficha.dicas.lote
                        Layout.fillWidth: true }
                Rotulo { text: "Quantidade (kg)" }
                Campo { chave: "quantidade"; dica: "Ex.: 1.500"; Layout.fillWidth: true }
            }
        }

        // Faixa 2: Problema | Decisão.
        RowLayout {
            Layout.fillWidth: true
            spacing: 16
            Cartao {
                titulo: "Problema"
                numero: 3
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredWidth: 1

                Rotulo { text: "Detectado por" }
                Lista { chave: "detectado"; ajuda: ficha.dicas.detectado; Layout.fillWidth: true }
                Rotulo { text: "Nome do detector" }
                ResponsavelEData { chaveNome: "detectado_resp"; chaveData: "detectado_data"
                                   dicaNome: "Quem achou o problema"; Layout.fillWidth: true }
                Rotulo { text: "Origem" }
                Lista { chave: "origem"; ajuda: ficha.dicas.origem; Layout.fillWidth: true }
                Rotulo { text: "Defeito" }
                ListaComNovo { chave: "defeito"; tipo: "defeito"; Layout.fillWidth: true }
                Rotulo { text: "Descrição"; Layout.alignment: Qt.AlignRight | Qt.AlignTop
                         Layout.topMargin: 11 }
                Campo { chave: "descricao"; multilinha: true
                        dica: "O que foi visto, em poucas palavras"; Layout.fillWidth: true }
                Rotulo { text: "Informações visuais"; Layout.alignment: Qt.AlignRight | Qt.AlignTop
                         Layout.topMargin: 11 }
                Campo { chave: "info_visuais"; multilinha: true
                        dica: "Aspecto, local da peça, fotos tiradas…"; Layout.fillWidth: true }
                Rotulo { text: "Responsável pela análise" }
                ResponsavelEData { prefixo: "analise"; Layout.fillWidth: true }
                Item { width: 1; height: 1; visible: ficha.licoes !== "" }
                Botao {
                    visible: ficha.licoes !== ""
                    texto: ficha.licoes
                    onClicado: ficha.verLicoes()
                }
            }
            Cartao {
                titulo: "Decisão"
                numero: 4
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredWidth: 1

                Rotulo { text: "Disposição" }
                ListaComNovo { chave: "disposicao"; tipo: "disposicao"
                               ajuda: ficha.dicas.disposicao; Layout.fillWidth: true }
                Rotulo { text: "Descrição da disposição"
                         Layout.alignment: Qt.AlignRight | Qt.AlignTop; Layout.topMargin: 11 }
                Campo { chave: "disposicao_desc"; multilinha: true
                        dica: "O que foi decidido fazer com o material"; Layout.fillWidth: true }
                Rotulo { text: "Orientação para retrabalho"
                         Layout.alignment: Qt.AlignRight | Qt.AlignTop; Layout.topMargin: 11 }
                Campo { chave: "orientacao"; multilinha: true
                        dica: "Como o retrabalho deve ser feito"; Layout.fillWidth: true }
                Rotulo { text: "Responsável pela orientação" }
                ResponsavelEData { chaveNome: "orientacao_resp"; chaveData: "orientacao_data"
                                   Layout.fillWidth: true }
                Rotulo { text: "Quantidade aprovada (kg)" }
                Campo { chave: "aprovada"; dica: "kg"; Layout.fillWidth: true }
                Rotulo { text: "Quantidade reprovada (kg)" }
                Campo { chave: "reprovada"; dica: "kg"; Layout.fillWidth: true }
            }
        }

        // Faixa 3: Aprovação após retrabalho | Ação corretiva e PDF.
        RowLayout {
            Layout.fillWidth: true
            spacing: 16
            Cartao {
                titulo: "Aprovação após retrabalho"
                numero: 5
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredWidth: 1

                Rotulo { text: "Disposição seguida?" }
                Escolha { chave: "aprov_seguida" }
                Rotulo { text: "Nova RNCP?" }
                Escolha { chave: "aprov_nova" }
                Rotulo { text: "Produto aprovado?" }
                Escolha { chave: "aprov_produto"
                          opcoes: [["sim", "Sim"], ["nao", "Não"], ["na", "N/A"]] }
                Rotulo { text: "Responsável pela aprovação" }
                ResponsavelEData { prefixo: "aprov"; Layout.fillWidth: true }
            }
            Cartao {
                titulo: "Ação corretiva e PDF"
                numero: 6
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredWidth: 1

                Rotulo { text: "Ação corretiva"; Layout.alignment: Qt.AlignRight | Qt.AlignTop
                         Layout.topMargin: 9 }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 4
                    Botao {
                        visible: ficha.botaoAcao !== ""
                        texto: ficha.botaoAcao
                        onClicado: ficha.abrirAcao()
                    }
                    Text { visible: ficha.avisoAcao !== ""; text: ficha.avisoAcao
                           color: cor.avisoTexto; font.pixelSize: 14; wrapMode: Text.Wrap
                           Layout.fillWidth: true }
                }
                Rotulo { text: "PDFs digitalizados"; Layout.alignment: Qt.AlignRight | Qt.AlignTop
                         Layout.topMargin: 11 }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 8
                    Repeater {
                        model: ficha.listaPdfs
                        delegate: RowLayout {
                            required property int index
                            required property var modelData
                            Layout.fillWidth: true
                            spacing: 10
                            Text { text: modelData.nome; color: cor.texto; font.pixelSize: 15
                                   elide: Text.ElideMiddle; Layout.fillWidth: true
                                   Layout.preferredWidth: 1; Layout.minimumWidth: 0 }
                            Botao { texto: "Abrir PDF"; onClicado: ficha.abrirPdf(index) }
                            Botao { visible: ficha.podeEditar; texto: "Remover"; icone: "delete"
                                    onClicado: ficha.removerPdf(index) }
                        }
                    }
                    Text { visible: ficha.listaPdfs.length === 0; text: "Nenhum PDF anexado"
                           color: cor.dica; font.italic: true; font.pixelSize: 15 }
                    Botao { visible: ficha.podeEditar; texto: "Anexar PDF"; icone: "add"
                            onClicado: ficha.escolherPdf() }
                }
            }
        }

        // Erros (vermelho) e o que falta (amarelo): só ocupam lugar quando têm texto.
        Text {
            visible: ficha.erros !== ""
            text: ficha.erros
            color: cor.erro
            font.pixelSize: 16
            font.bold: true
            wrapMode: Text.Wrap
            Layout.fillWidth: true
        }
        Text {
            visible: ficha.pendentes !== ""
            text: ficha.pendentes
            color: cor.avisoTexto
            font.pixelSize: 15
            wrapMode: Text.Wrap
            Layout.fillWidth: true
        }
    }
}
