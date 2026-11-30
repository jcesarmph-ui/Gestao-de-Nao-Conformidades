// Indicadores: período em pílulas + exportar; cartões; Pareto e RNCs por mês; rankings.
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: pagina
    property var cor: ponte.cores
    spacing: 16

    // Faixa de cima: período e exportar.
    RowLayout {
        Layout.fillWidth: true
        Layout.topMargin: 14
        spacing: 8
        Text { text: "Período:"; color: cor.dica; font.pixelSize: 15; Layout.rightMargin: 4 }
        Repeater {
            model: indicadores.periodos
            delegate: Rectangle {
                required property string modelData
                required property int index
                readonly property bool escolhido: indicadores.periodo === index
                implicitWidth: nome.implicitWidth + 32
                implicitHeight: 40
                radius: 20
                color: escolhido ? cor.pilula : (toque.containsMouse ? cor.mouse : cor.cartao)
                Text {
                    id: nome
                    anchors.centerIn: parent
                    text: modelData
                    color: escolhido ? cor.pilulaTexto : cor.texto
                    font.pixelSize: 15; font.bold: escolhido
                }
                MouseArea {
                    id: toque
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: indicadores.escolherPeriodo(index)
                }
            }
        }
        Text { text: indicadores.contagem; color: cor.dica; font.pixelSize: 15; font.italic: true
               Layout.leftMargin: 10 }
        Item { Layout.fillWidth: true }
        Botao {
            texto: "Exportar para o Power BI"; cor: pagina.cor
            onClicado: indicadores.exportar()
            HoverHandler { id: mouseExportar }
            ToolTip.visible: mouseExportar.hovered
            ToolTip.delay: 400
            ToolTip.text: "Grava as tabelas de RNCs e ações corretivas (CSV) numa pasta, para "
                          + "abrir no Power BI (Obter dados → Texto/CSV) ou no Excel."
        }
    }
    Text {
        visible: indicadores.exportado !== ""
        text: indicadores.exportado
        color: indicadores.exportadoErro ? cor.erro : cor.dica
        font.pixelSize: 14; font.italic: !indicadores.exportadoErro; wrapMode: Text.Wrap
        Layout.fillWidth: true
    }

    // Faixa 1: cartões do mesmo tamanho.
    RowLayout {
        Layout.fillWidth: true
        spacing: 16
        Repeater {
            model: indicadores.cartoes
            delegate: Rectangle {
                required property var modelData
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                implicitHeight: 128
                radius: 28
                color: cor.cartao
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 20
                    spacing: 2
                    Text { text: modelData.valor; color: cor.numero
                           font.pixelSize: 36; font.bold: true }
                    Text { text: modelData.nome; color: cor.texto; font.pixelSize: 15 }
                    Text { text: modelData.detalhe; color: cor.dica; font.pixelSize: 13
                           font.italic: true; elide: Text.ElideRight; Layout.fillWidth: true }
                }
                HoverHandler { id: mouse }
                ToolTip.visible: mouse.hovered
                ToolTip.text: modelData.dica
                ToolTip.delay: 400
            }
        }
    }

    // Faixa 2: Pareto e RNCs por mês, mesma altura e largura.
    RowLayout {
        Layout.fillWidth: true
        Layout.fillHeight: true
        Layout.minimumHeight: 330
        spacing: 16
        Repeater {
            model: [
                {titulo: "Pareto dos defeitos", pareto: true,
                 dica: "Os defeitos do que mais acontece para o que menos acontece. A linha "
                       + "mostra a % acumulada; as barras em destaque somam até 80% — é por "
                       + "elas que vale começar a ação corretiva.",
                 vazio: "Nenhuma RNC com defeito no período."},
                {titulo: "RNCs por mês (últimos 12 meses)", pareto: false,
                 dica: "Para ver se as RNCs estão caindo depois das ações (o C do PDCA: checar).",
                 vazio: "Nenhuma RNC nos últimos 12 meses."}
            ]
            delegate: Rectangle {
                required property var modelData
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredWidth: 1
                radius: 28
                color: cor.cartao
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 22
                    spacing: 6
                    Text { text: modelData.titulo; color: cor.texto; font.pixelSize: 18; font.bold: true }
                    Text { text: modelData.dica; color: cor.dica; font.pixelSize: 13; font.italic: true
                           wrapMode: Text.Wrap; Layout.fillWidth: true }
                    GraficoBarras {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        Layout.topMargin: 8
                        cor: pagina.cor
                        pareto: modelData.pareto
                        vazio: modelData.vazio
                        barras: modelData.pareto ? indicadores.pareto : indicadores.meses
                    }
                }
            }
        }
    }

    // Faixa 3: rankings.
    RowLayout {
        Layout.fillWidth: true
        spacing: 16
        Repeater {
            model: indicadores.rankings
            delegate: Rectangle {
                id: caixa
                required property var modelData
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                Layout.alignment: Qt.AlignTop
                implicitHeight: 2 * 22 + 30 + 34 + 8 * 34
                radius: 28
                color: cor.cartao
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 22
                    spacing: 0
                    Text { text: caixa.modelData.titulo; color: cor.texto; font.pixelSize: 18
                           font.bold: true; Layout.bottomMargin: 8 }
                    Repeater {
                        model: [{nome: caixa.modelData.primeira, quantidade: "RNCs",
                                 porcento: "%", kg: "kg", cabecalho: true}]
                                .concat(caixa.modelData.linhas)
                        delegate: Rectangle {
                            required property var modelData
                            Layout.fillWidth: true
                            implicitHeight: 34
                            color: "transparent"
                            Rectangle { anchors.bottom: parent.bottom; width: parent.width
                                        height: 1; color: cor.linha }
                            RowLayout {
                                anchors.fill: parent
                                anchors.leftMargin: 4; anchors.rightMargin: 4
                                spacing: 12
                                Text { text: modelData.nome; Layout.fillWidth: true
                                       elide: Text.ElideRight; font.pixelSize: 14
                                       color: modelData.cabecalho ? cor.dica : cor.texto
                                       font.bold: !!modelData.cabecalho }
                                Repeater {
                                    model: [["quantidade", 46], ["porcento", 46], ["kg", 90]]
                                    delegate: Text {
                                        required property var modelData
                                        Layout.preferredWidth: modelData[1]
                                        horizontalAlignment: Text.AlignRight
                                        text: parent.parent.modelData[modelData[0]]
                                        font.pixelSize: 14
                                        color: parent.parent.modelData.cabecalho ? cor.dica : cor.texto
                                        font.bold: !!parent.parent.modelData.cabecalho
                                    }
                                }
                            }
                        }
                    }
                    Text {
                        visible: caixa.modelData.linhas.length === 0
                        text: "Nada no período."
                        color: cor.dica; font.italic: true; font.pixelSize: 14
                        Layout.topMargin: 8
                    }
                    Item { Layout.fillHeight: true }
                }
            }
        }
    }
}
