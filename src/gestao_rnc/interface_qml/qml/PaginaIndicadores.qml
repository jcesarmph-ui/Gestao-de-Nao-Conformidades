// Painel (indicadores + registros): período em pílulas + Power BI; cartões; Pareto e por mês;
// rankings; e a lista dos registros do período, clicável (abre a ficha). Clicar numa barra do
// Pareto mostra só os registros daquele defeito/motivo.
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Flickable {
    id: rolagem
    property var cor: ponte.cores
    contentHeight: pagina.implicitHeight + 24
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: BarraRolagem {}

ColumnLayout {
    id: pagina
    width: rolagem.width - 12
    property var cor: ponte.cores
    spacing: 16

    // Faixa de cima: período e exportar.
    RowLayout {
        Layout.fillWidth: true
        Layout.topMargin: 14
        spacing: 8
        Text { text: "Registro:"; color: cor.dica; font.pixelSize: 15; Layout.rightMargin: 4 }
        Repeater {
            model: indicadores.tipos
            delegate: Rectangle {
                required property string modelData
                required property int index
                readonly property bool escolhido: indicadores.tipo === index
                implicitWidth: nomeTipo.implicitWidth + 32
                implicitHeight: 40
                radius: 20
                color: escolhido ? cor.pilula : (toqueTipo.containsMouse ? cor.mouse : cor.cartao)
                Text {
                    id: nomeTipo
                    anchors.centerIn: parent
                    text: modelData
                    color: escolhido ? cor.pilulaTexto : cor.texto
                    font.pixelSize: 15; font.bold: escolhido
                }
                MouseArea {
                    id: toqueTipo
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: indicadores.escolherTipo(index)
                }
            }
        }
        Text { text: "Período:"; color: cor.dica; font.pixelSize: 15
               Layout.leftMargin: 14; Layout.rightMargin: 4 }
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
            ToolTip.text: "Grava as tabelas de RNCs, devoluções e ações corretivas (CSV) numa pasta, para "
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

    // Faixa das ações corretivas (vêm do painel antigo): clicar abre a lista de ações.
    RowLayout {
        Layout.fillWidth: true
        spacing: 16
        Repeater {
            model: ponte.cartoes.slice(2)
            delegate: Rectangle {
                required property var modelData
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                implicitHeight: 84
                radius: 24
                color: toqueAcao.containsMouse ? cor.mouse : cor.cartao
                RowLayout {
                    anchors.fill: parent
                    anchors.margins: 18
                    spacing: 14
                    Text { text: modelData.valor; color: cor.numero
                           font.pixelSize: 32; font.bold: true }
                    Text { text: modelData.nome; color: cor.texto; font.pixelSize: 15
                           wrapMode: Text.Wrap; Layout.fillWidth: true }
                }
                MouseArea {
                    id: toqueAcao
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: ponte.abrirPagina(3)
                }
                ToolTip.visible: toqueAcao.containsMouse
                ToolTip.text: modelData.dica + " — clique para abrir as ações corretivas"
                ToolTip.delay: 400
            }
        }
    }

    // Faixa 2: Pareto e RNCs por mês, mesma altura e largura.
    RowLayout {
        Layout.fillWidth: true
        Layout.preferredHeight: 360
        spacing: 16
        Repeater {
            model: [
                {titulo: indicadores.textos.pareto, pareto: true,
                 dica: "Os itens do que mais acontece para o que menos acontece. A linha "
                       + "mostra a % acumulada; as barras em destaque somam até 80% — é por "
                       + "elas que vale começar a ação corretiva.",
                 vazio: indicadores.textos.vazio_pareto},
                {titulo: indicadores.textos.mes, pareto: false,
                 dica: indicadores.textos.dica_mes,
                 vazio: indicadores.textos.vazio_mes}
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
                        clicavel: modelData.pareto
                        onClicouBarra: (nome) => indicadores.filtrar(nome)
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
                        model: [{nome: caixa.modelData.primeira, quantidade: indicadores.textos.registro,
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


    // Faixa 4: registros do período (clique abre a ficha).
    Rectangle {
        Layout.fillWidth: true
        implicitHeight: listaRegistros.implicitHeight + 44
        radius: 28
        color: cor.cartao
        ColumnLayout {
            id: listaRegistros
            anchors.fill: parent
            anchors.margins: 22
            spacing: 0
            RowLayout {
                Layout.fillWidth: true
                Layout.bottomMargin: 8
                spacing: 12
                Text { text: indicadores.tituloRegistros; color: cor.texto; font.pixelSize: 18
                       font.bold: true }
                Rectangle {
                    visible: indicadores.filtro !== ""
                    implicitWidth: chipFiltro.implicitWidth + 28
                    implicitHeight: 32
                    radius: 16
                    color: cor.pilula
                    Text { id: chipFiltro; anchors.centerIn: parent
                           text: "só " + indicadores.filtro + "   ✕"; color: cor.pilulaTexto
                           font.pixelSize: 14; font.bold: true }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                onClicked: indicadores.filtrar("") }
                }
                Text { visible: indicadores.filtro === "" && indicadores.registros.length > 0
                       text: "Clique numa barra do Pareto para ver só aquele " + (indicadores.tipo === 1 ? "motivo" : "defeito") + "."
                       color: cor.dica; font.pixelSize: 13; font.italic: true }
                Item { Layout.fillWidth: true }
            }
            Text {
                visible: indicadores.registros.length === 0
                text: "Nenhum registro no período."
                color: cor.dica; font.italic: true; font.pixelSize: 15
                Layout.topMargin: 6
            }
            Repeater {
                model: indicadores.registros
                delegate: Rectangle {
                    required property var modelData
                    Layout.fillWidth: true
                    implicitHeight: 44
                    radius: 12
                    color: toqueRegistro.containsMouse ? cor.mouse : "transparent"
                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 10
                        anchors.rightMargin: 10
                        spacing: 14
                        Text { text: modelData.numero; color: cor.texto; font.bold: true
                               font.pixelSize: 15; Layout.preferredWidth: 80 }
                        Text { text: modelData.data; color: cor.texto; font.pixelSize: 15
                               Layout.preferredWidth: 100 }
                        Text { text: modelData.cliente; color: cor.texto; font.pixelSize: 15
                               elide: Text.ElideRight; Layout.fillWidth: true
                               Layout.preferredWidth: 3 }
                        Text { text: modelData.defeito; color: cor.texto; font.pixelSize: 15
                               elide: Text.ElideRight; Layout.fillWidth: true
                               Layout.preferredWidth: 3 }
                        Text { text: modelData.origem; color: cor.texto; font.pixelSize: 15
                               elide: Text.ElideRight; Layout.fillWidth: true
                               Layout.preferredWidth: 2 }
                        Item {
                            Layout.preferredWidth: 130
                            implicitHeight: 24
                            Etiqueta { anchors.right: parent.right; texto: modelData.etiqueta
                                       corFundo: cor[modelData.cor] }
                        }
                    }
                    Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1
                                color: cor.linha; visible: !toqueRegistro.containsMouse }
                    MouseArea {
                        id: toqueRegistro
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: indicadores.abrirRegistro(modelData.id)
                    }
                }
            }
            Text {
                visible: indicadores.maisRegistros !== ""
                text: indicadores.maisRegistros
                color: cor.dica; font.italic: true; font.pixelSize: 14
                Layout.topMargin: 8
            }
        }
    }
}
}
