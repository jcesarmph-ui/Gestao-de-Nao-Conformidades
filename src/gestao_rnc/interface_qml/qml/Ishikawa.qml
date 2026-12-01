// Diagrama de Ishikawa (espinha de peixe) desenhado: seis caixas (6M), três em cima e três
// embaixo, ligadas por linhas inclinadas à espinha central, que termina na "cabeça" com o
// problema. O usuário só digita nas caixas (uma causa por linha).
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: diagrama
    property var cor: ponte.cores
    readonly property int alturaEspinha: 64
    readonly property int larguraCabeca: 240
    implicitHeight: 2 * 190 + alturaEspinha

    // Linhas: espinha central e as seis espinhas inclinadas.
    Canvas {
        id: tela
        anchors.fill: parent
        onPaint: {
            const c = getContext("2d")
            c.reset()
            c.strokeStyle = diagrama.cor.dica
            c.lineWidth = 3
            const meio = cima.height + diagrama.alturaEspinha / 2
            const fim = width - diagrama.larguraCabeca
            c.beginPath(); c.moveTo(0, meio); c.lineTo(fim, meio); c.stroke()
            c.lineWidth = 2
            const larg = (fim - 2 * 24) / 3
            for (let i = 0; i < 3; i++) {
                const x = i * (larg + 24) + larg / 2
                c.beginPath(); c.moveTo(x, cima.height); c.lineTo(x + 50, meio); c.stroke()
                c.beginPath(); c.moveTo(x, meio + diagrama.alturaEspinha / 2)
                c.lineTo(x + 50, meio); c.stroke()
            }
        }
        Connections {
            target: ponte
            function onTemaMudou() { tela.requestPaint() }
        }
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
    }

    component Familia: ColumnLayout {
        property int indice
        spacing: 4
        Text {
            text: ficha.seisM[indice].nome
            color: cor.texto; font.pixelSize: 16; font.bold: true
            HoverHandler { id: mouseNome }
            ToolTip.visible: mouseNome.hovered
            ToolTip.text: ficha.seisM[indice].dica
            ToolTip.delay: 400
        }
        Campo {
            chave: "ish" + indice
            multilinha: true
            implicitHeight: 150
            dica: "Uma causa por linha"
            Layout.fillWidth: true
        }
    }

    RowLayout {
        id: cima
        anchors.left: parent.left
        anchors.top: parent.top
        width: parent.width - diagrama.larguraCabeca
        height: 190
        spacing: 24
        Repeater {
            model: 3
            delegate: Familia { required property int index; indice: index
                                Layout.fillWidth: true; Layout.preferredWidth: 1 }
        }
    }
    RowLayout {
        anchors.left: parent.left
        anchors.bottom: parent.bottom
        width: parent.width - diagrama.larguraCabeca
        height: 190
        spacing: 24
        Repeater {
            model: 3
            delegate: Familia { required property int index; indice: index + 3
                                Layout.fillWidth: true; Layout.preferredWidth: 1 }
        }
    }
    // Cabeça: o problema.
    Rectangle {
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        width: diagrama.larguraCabeca - 16
        height: 120
        radius: 20
        color: cor.pilula
        Text {
            anchors.fill: parent
            anchors.margins: 14
            text: ficha.cabeca
            color: cor.pilulaTexto
            font.pixelSize: 16
            font.bold: true
            wrapMode: Text.Wrap
            elide: Text.ElideRight
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
        }
    }
}
