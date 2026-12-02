// Gráfico de barras em pé. Com `pareto: true` desenha também a linha da % acumulada
// (eixo da direita, 0–100%) e a marca tracejada dos 80%. Cada barra: {nome, quantidade,
// fracao (0–1 da maior), acumulado (%), destaque}.
import QtQuick
import QtQuick.Controls

Item {
    id: grafico
    property var cor: ponte.cores
    property var barras: []
    property bool pareto: false
    property string vazio: ""
    property bool clicavel: false       // clicar numa barra avisa (ex.: filtrar a lista)
    signal clicouBarra(string nome)

    readonly property real margemDireita: pareto ? 44 : 6
    readonly property real alturaRotulo: 46
    readonly property real topo: 24
    readonly property real areaAltura: height - topo - alturaRotulo
    readonly property real largura: barras.length ? (width - margemDireita) / barras.length : 0

    Text {
        anchors.centerIn: parent
        visible: grafico.barras.length === 0 || !grafico.barras.some(b => b.quantidade > 0)
        text: grafico.vazio
        color: cor.dica; font.italic: true; font.pixelSize: 15
    }

    // Linhas de fundo (0, 25, 50, 75, 100% da maior barra).
    Repeater {
        model: 5
        delegate: Rectangle {
            required property int index
            x: 0; width: grafico.width - grafico.margemDireita; height: 1
            y: grafico.topo + grafico.areaAltura * (1 - index / 4)
            color: cor.linha
            visible: grafico.barras.length > 0
        }
    }

    Repeater {
        model: grafico.barras
        delegate: Item {
            id: coluna
            required property var modelData
            required property int index
            x: index * grafico.largura
            width: grafico.largura
            height: grafico.height
            Rectangle {
                id: barra
                anchors.horizontalCenter: parent.horizontalCenter
                width: Math.min(64, coluna.width * 0.62)
                height: Math.max(modelData.quantidade > 0 ? 3 : 0,
                                 grafico.areaAltura * modelData.fracao)
                y: grafico.topo + grafico.areaAltura - height
                radius: Math.min(10, width / 3)
                color: modelData.destaque ? cor.numero : cor.dica
                opacity: modelData.destaque ? 1 : 0.55
                HoverHandler { id: mouse; cursorShape: grafico.clicavel ? Qt.PointingHandCursor
                                                                        : Qt.ArrowCursor }
                TapHandler { enabled: grafico.clicavel
                             onTapped: grafico.clicouBarra(modelData.nome) }
                ToolTip.visible: mouse.hovered
                ToolTip.delay: 300
                ToolTip.text: modelData.nome + ": " + modelData.quantidade
                              + (grafico.pareto ? "  (acumulado " + modelData.acumulado.toFixed(0) + "%)" : "")
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                y: barra.y - 20
                visible: modelData.quantidade > 0
                text: modelData.quantidade
                color: cor.texto; font.pixelSize: 14; font.bold: true
            }
            Text {
                y: grafico.topo + grafico.areaAltura + 6
                width: coluna.width - 4; x: 2
                height: grafico.alturaRotulo - 6
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.Wrap; elide: Text.ElideRight; maximumLineCount: 2
                text: modelData.nome
                color: cor.dica; font.pixelSize: 12
            }
        }
    }

    // Pareto: marca dos 80% e linha acumulada.
    Canvas {
        id: linha
        anchors.fill: parent
        visible: grafico.pareto && grafico.barras.length > 0
        property var corLinha: cor.texto
        property var corDica: cor.dica
        onCorLinhaChanged: requestPaint()
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        Connections { target: grafico; function onBarrasChanged() { linha.requestPaint() } }
        onPaint: {
            const c = getContext("2d")
            c.reset()
            const y = p => grafico.topo + grafico.areaAltura * (1 - p / 100)
            const direita = grafico.width - grafico.margemDireita
            c.strokeStyle = corDica; c.lineWidth = 1
            c.setLineDash([5, 4])
            c.beginPath(); c.moveTo(0, y(80)); c.lineTo(direita, y(80)); c.stroke()
            c.setLineDash([])
            c.fillStyle = corDica
            c.font = "12px 'Segoe UI'"
            for (const p of [0, 50, 80, 100])
                c.fillText(p + "%", direita + 6, y(p) + 4)
            c.strokeStyle = corLinha; c.fillStyle = corLinha; c.lineWidth = 2
            c.beginPath()
            grafico.barras.forEach((b, i) => {
                const x = (i + 0.5) * grafico.largura
                if (i === 0) c.moveTo(x, y(b.acumulado)); else c.lineTo(x, y(b.acumulado))
            })
            c.stroke()
            grafico.barras.forEach((b, i) => {
                c.beginPath()
                c.arc((i + 0.5) * grafico.largura, y(b.acumulado), 4, 0, 2 * Math.PI)
                c.fill()
            })
        }
    }
}
