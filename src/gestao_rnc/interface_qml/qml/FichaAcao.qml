// Ficha da ação corretiva (8D), página dentro da janela. Em cima: voltar, número, título,
// abertura e situação; depois as abas D1 a D8 em pílulas; cada aba num cartão com a explicação
// para quem não é da Qualidade. Aqui o nome `ficha` é a ação corretiva.
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Flickable {
    id: pagina
    property var cor: ponte.cores
    property int aba: 0
    contentHeight: coluna.implicitHeight + 20
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: ScrollBar {
        policy: ScrollBar.AsNeeded
        width: 10
        background: Item {}
        contentItem: Rectangle { implicitWidth: 6; radius: 3; color: cor.dica; opacity: 0.5 }
    }
    Connections {
        target: ficha
        function onCarregou() { pagina.aba = 0; pagina.contentY = 0 }
    }

    component Ajuda: Text {
        color: cor.dica; font.pixelSize: 15; font.italic: true; wrapMode: Text.Wrap
        Layout.fillWidth: true
    }
    component Aba: Rectangle {
        default property alias conteudo: dentro.data
        property string ajuda
        radius: 28
        color: cor.cartao
        implicitHeight: dentro.implicitHeight + 44
        ColumnLayout {
            id: dentro
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.margins: 22
            spacing: 14
            Ajuda { text: parent.parent.ajuda }
        }
    }
    component Porques: Rectangle {
        property string titulo
        property string prefixo
        property string causa
        radius: 20
        color: cor.fundo
        implicitHeight: grade.implicitHeight + 32
        GridLayout {
            id: grade
            anchors.fill: parent
            anchors.margins: 16
            columns: 2
            columnSpacing: 12
            rowSpacing: 8
            Text { text: parent.parent.titulo; color: cor.texto; font.pixelSize: 16
                   font.bold: true; Layout.columnSpan: 2 }
            Repeater {
                model: 5
                delegate: RowLayout {
                    required property int index
                    Layout.columnSpan: 2
                    Layout.fillWidth: true
                    spacing: 12
                    Text { text: (index + 1) + "º Por quê?"; color: cor.dica; font.pixelSize: 15
                           Layout.preferredWidth: 100; horizontalAlignment: Text.AlignRight }
                    Campo { chave: grade.parent.prefixo + index; Layout.fillWidth: true }
                }
            }
            Text { text: "Causa raiz"; color: cor.numero; font.pixelSize: 15; font.bold: true
                   Layout.preferredWidth: 100; horizontalAlignment: Text.AlignRight }
            Campo { chave: grade.parent.causa; dica: "A causa raiz a que se chegou"
                    Layout.fillWidth: true }
        }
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
            Botao { texto: "‹  Voltar"; onClicado: ficha.voltar() }
            Text {
                text: ficha.numero
                color: cor.numero
                font.pixelSize: 28
                font.bold: true
                Layout.leftMargin: 8
            }
            Etiqueta { visible: ficha.nova; texto: "NOVA"; corFundo: cor.info }
            Etiqueta { visible: !ficha.podeEditar; texto: "SOMENTE CONSULTA"; corFundo: cor.aviso }
            Etiqueta { texto: "Situação: " + ficha.situacao
                       corFundo: ficha.situacao === "Encerrada" ? cor.certo : cor.dica }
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
        RowLayout {
            Layout.fillWidth: true
            spacing: 12
            Text { text: "Título"; color: cor.dica; font.pixelSize: 15 }
            Campo { chave: "titulo"; dica: "Resumo em poucas palavras (ex.: Oxidação nas sobras)"
                    Layout.fillWidth: true; Layout.preferredWidth: 900 }
            Text { text: "Aberta em"; color: cor.dica; font.pixelSize: 15; Layout.leftMargin: 8 }
            CampoData { chave: "aberta"; Layout.preferredWidth: 280; Layout.maximumWidth: 280 }
        }

        // Abas D1 a D8 em pílulas.
        Flow {
            Layout.fillWidth: true
            spacing: 8
            Repeater {
                model: ficha.abas
                delegate: Rectangle {
                    required property string modelData
                    required property int index
                    readonly property bool aberta: index === pagina.aba
                    width: nomeAba.implicitWidth + 32
                    height: 40
                    radius: 20
                    color: aberta ? cor.pilula : (toqueAba.containsMouse ? cor.mouse : cor.cartao)
                    Text { id: nomeAba; anchors.centerIn: parent; text: modelData
                           color: aberta ? cor.pilulaTexto : cor.texto; font.pixelSize: 15
                           font.bold: aberta }
                    MouseArea { id: toqueAba; anchors.fill: parent; hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: pagina.aba = index }
                }
            }
        }

        StackLayout {
            id: abas
            Layout.fillWidth: true
            currentIndex: pagina.aba
            // Altura da aba aberta (senão todas ficam da altura da maior e sobra buraco).
            Layout.preferredHeight: children[currentIndex] ? children[currentIndex].implicitHeight : 0

            // D1 — problema e RNCs ligadas.
            Aba {
                ajuda: ficha.dicas.D1
                GridLayout {
                    Layout.fillWidth: true
                    columns: 2
                    columnSpacing: 16
                    rowSpacing: 10
                    Rotulo { text: "Problema"; Layout.alignment: Qt.AlignRight | Qt.AlignTop
                             Layout.topMargin: 11 }
                    Campo { chave: "problema"; multilinha: true; implicitHeight: 110
                            dica: "O quê, onde, quando, quanto (fatos, sem culpar ninguém)"
                            Layout.fillWidth: true }
                    Rotulo { text: "Abrangência"; Layout.alignment: Qt.AlignRight | Qt.AlignTop
                             Layout.topMargin: 11 }
                    Campo { chave: "abrangencia"; multilinha: true
                            dica: "Pode estar acontecendo em outro produto, lote, cliente ou processo parecido?"
                            Layout.fillWidth: true }
                }
                Text { text: "RNCs desta ação (marque as que têm o mesmo problema)"
                       color: cor.texto; font.pixelSize: 16; font.bold: true }
                Repeater {
                    model: ficha.rncs
                    delegate: CheckBox {
                        id: caixaRnc
                        required property var modelData
                        checked: modelData.marcada
                        enabled: ficha.podeEditar
                        onToggled: ficha.marcarRnc(modelData.id, checked)
                        indicator: Rectangle {
                            x: caixaRnc.leftPadding; y: (caixaRnc.height - height) / 2
                            width: 22; height: 22; radius: 6
                            color: caixaRnc.checked ? cor.numero : "transparent"
                            border.color: caixaRnc.checked ? cor.numero : cor.dica
                            border.width: 2
                            Text { anchors.centerIn: parent; text: "✓"; visible: caixaRnc.checked
                                   color: cor.pilulaTexto; font.pixelSize: 15; font.bold: true }
                        }
                        contentItem: Text {
                            leftPadding: 32; text: modelData.texto; font.pixelSize: 15
                            color: cor.texto; verticalAlignment: Text.AlignVCenter
                        }
                    }
                }
            }

            // D2 — equipe.
            Aba {
                ajuda: ficha.dicas.D2
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 12
                    visible: ficha.podeEditar
                    CampoSugestoes { chave: "pessoa"; Layout.fillWidth: true
                                     dica: "Nome da pessoa (aparecem os nomes já usados)" }
                    Botao { texto: "Adicionar à equipe"; icone: "add"
                            onClicado: ficha.adicionarPessoa()
                            Layout.alignment: Qt.AlignTop }
                }
                Text { visible: ficha.pessoasEquipe.length === 0; text: "Ninguém na equipe ainda."
                       color: cor.dica; font.italic: true; font.pixelSize: 15 }
                Flow {
                    Layout.fillWidth: true
                    spacing: 10
                    Repeater {
                        model: ficha.pessoasEquipe
                        delegate: Rectangle {
                            required property string modelData
                            width: linhaPessoa.implicitWidth + 28
                            height: 40
                            radius: 20
                            color: cor.campo
                            RowLayout {
                                id: linhaPessoa
                                anchors.centerIn: parent
                                spacing: 8
                                Text { text: modelData; color: cor.texto; font.pixelSize: 15 }
                                Rectangle {
                                    visible: ficha.podeEditar
                                    width: 24; height: 24; radius: 12
                                    color: tirar.containsMouse ? cor.mouse : "transparent"
                                    Text { anchors.centerIn: parent; text: "×"; color: cor.dica
                                           font.pixelSize: 18 }
                                    MouseArea { id: tirar; anchors.fill: parent; hoverEnabled: true
                                                cursorShape: Qt.PointingHandCursor
                                                onClicked: ficha.tirarPessoa(modelData) }
                                    ToolTip.visible: tirar.containsMouse
                                    ToolTip.text: "Tirar da equipe"
                                }
                            }
                        }
                    }
                }
            }

            // D3 — contenção.
            Aba {
                ajuda: ficha.dicas.D3
                GridLayout {
                    Layout.fillWidth: true
                    columns: 2
                    columnSpacing: 16
                    rowSpacing: 10
                    Rotulo { text: "Contenção"; Layout.alignment: Qt.AlignRight | Qt.AlignTop
                             Layout.topMargin: 11 }
                    Campo { chave: "contencao"; multilinha: true; implicitHeight: 110
                            dica: "Ex.: separar e inspecionar todo o estoque do mesmo lote; avisar o cliente; trocar o material"
                            Layout.fillWidth: true }
                    Rotulo { text: "Feita em" }
                    CampoData { chave: "contencao_feita"; formato: "dd/mm/aaaa"
                                Layout.preferredWidth: 320 }
                    Rotulo { text: "Prazo" }
                    Text { text: ficha.prazoContencao; color: cor.texto; font.pixelSize: 16
                           font.bold: true }
                }
            }

            // D4 — onde falhou.
            Aba {
                ajuda: ficha.dicas.D4
                GridLayout {
                    Layout.fillWidth: true
                    columns: 2
                    columnSpacing: 16
                    rowSpacing: 10
                    Rotulo { text: "Onde nasceu" }
                    Lista { chave: "etapa_ocorrencia"; ajuda: "Onde o problema foi criado."
                            Layout.preferredWidth: 400 }
                    Rotulo { text: "Onde foi percebido" }
                    Lista { chave: "etapa_deteccao"; ajuda: "Onde o problema foi percebido."
                            Layout.preferredWidth: 400 }
                    Rotulo { text: "Modo de falha"; Layout.alignment: Qt.AlignRight | Qt.AlignTop
                             Layout.topMargin: 11 }
                    Campo { chave: "modo_falha"; multilinha: true; implicitHeight: 110
                            dica: "Como a falha aconteceu nessa etapa (ex.: plástico rasgado deixou entrar umidade)"
                            Layout.fillWidth: true }
                }
            }

            // D5 — causa raiz: Ishikawa e 5 Porquês.
            Aba {
                ajuda: ficha.dicas.D5
                Text { text: "Ishikawa — espinha de peixe (6M)"; color: cor.texto
                       font.pixelSize: 17; font.bold: true }
                Ajuda { text: ficha.dicas.ishikawa }
                Ishikawa { Layout.fillWidth: true }
                Ajuda { text: ficha.dicas.porques; Layout.topMargin: 8 }
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 16
                    Porques { titulo: "Ocorrência — por que aconteceu?"; prefixo: "po"
                              causa: "causa_oc"; Layout.fillWidth: true
                              Layout.preferredWidth: 1 }
                    Porques { titulo: "Detecção — por que ninguém percebeu antes?"
                              prefixo: "pd"; causa: "causa_de"; Layout.fillWidth: true
                              Layout.preferredWidth: 1 }
                }
            }

            // D6 — ações (8 linhas).
            Aba {
                ajuda: ficha.dicas.D6
                GridLayout {
                    Layout.fillWidth: true
                    columns: 6
                    columnSpacing: 8
                    rowSpacing: 8
                    Repeater {
                        model: ["O que fazer", "Tipo", "Responsável", "Prazo", "Custo (R$)",
                                "Concluída em"]
                        delegate: Text { required property string modelData; text: modelData
                                         color: cor.dica; font.pixelSize: 14; font.bold: true }
                    }
                    Repeater {
                        model: 8 * 6
                        delegate: Loader {
                            required property int index
                            readonly property int linha: Math.floor(index / 6)
                            readonly property int col: index % 6
                            Layout.fillWidth: true
                            Layout.preferredWidth: [3.0, 2.5, 1.6, 2.1, 1.0, 2.1][col]
                            sourceComponent: col === 1 ? tipo : (col === 3 || col === 5 ? data : texto)
                            Component { id: texto
                                Campo { chave: "t" + linha + "_" + (col === 0 ? "desc" : col === 2 ? "resp" : "custo") } }
                            Component { id: tipo
                                Lista { chave: "t" + linha + "_tipo"; grupo: "tipo" } }
                            Component { id: data
                                CampoData { chave: "t" + linha + "_" + (col === 3 ? "prazo" : "concl")
                                            formato: "dd/mm/aaaa" } }
                        }
                    }
                }
                RowLayout {
                    Layout.fillWidth: true
                    Ajuda { text: "Datas em dd/mm/aaaa; custo em reais (ex.: 350,00)." }
                    Text { text: "Custo total: " + ficha.custoTotal; color: cor.texto
                           font.pixelSize: 16; font.bold: true }
                }
            }

            // D7 — padronizar.
            Aba {
                ajuda: ficha.dicas.D7
                Text { text: "O que foi atualizado"; color: cor.texto; font.pixelSize: 16
                       font.bold: true }
                GridLayout {
                    Layout.fillWidth: true
                    columns: 2
                    rowSpacing: 6
                    Repeater {
                        model: ficha.padronizar
                        delegate: Marcar { required property var modelData
                                           chave: modelData.chave; text: modelData.texto }
                    }
                }
                Campo { chave: "padronizar_texto"; multilinha: true; implicitHeight: 110
                        dica: "Quais documentos mudaram (código e revisão) e onde a solução também vale"
                        Layout.fillWidth: true }
            }

            // D8 — eficácia e lição aprendida.
            Aba {
                ajuda: ficha.dicas.D8
                GridLayout {
                    Layout.fillWidth: true
                    columns: 2
                    columnSpacing: 16
                    rowSpacing: 10
                    Rotulo { text: "Verificar a partir de" }
                    Text { text: ficha.verificarEm; color: cor.texto; font.pixelSize: 16
                           font.bold: true }
                    Rotulo { text: "Verificação"; Layout.alignment: Qt.AlignRight | Qt.AlignTop
                             Layout.topMargin: 11 }
                    Campo { chave: "eficacia_texto"; multilinha: true; implicitHeight: 110
                            dica: "O que foi conferido (lotes, datas, se o problema voltou)"
                            Layout.fillWidth: true }
                    Rotulo { text: "Resultado" }
                    Lista { chave: "resultado"; Layout.preferredWidth: 320 }
                    Rotulo { text: "Encerrada em" }
                    CampoData { chave: "encerrada"; formato: "dd/mm/aaaa"
                                Layout.preferredWidth: 320 }
                }
                Botao {
                    visible: ficha.botaoLicao !== ""
                    texto: ficha.botaoLicao
                    onClicado: ficha.abrirLicao()
                }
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
