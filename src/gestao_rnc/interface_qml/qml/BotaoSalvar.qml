// SALVAR com retorno claro: erro em vermelho AO LADO do botão (o usuário vê na hora, sem rolar
// a tela), ícone de carregando enquanto grava e ícone de salvou (✔) ou não salvou (✖).
// Regra do usuário (2026-12-03): vale para todas as fichas. `ficha.salvar()` devolve se gravou.
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

RowLayout {
    id: bloco
    property var cor: ponte.cores
    property string estado: ""        // "", "salvando", "ok" ou "erro"
    spacing: 12

    Text {
        visible: ficha.erros !== ""
        text: ficha.erros
        color: cor.erro
        font.pixelSize: 15
        font.bold: true
        wrapMode: Text.Wrap
        horizontalAlignment: Text.AlignRight
        Layout.maximumWidth: 560
        Layout.alignment: Qt.AlignVCenter
    }
    // Carregando / salvou / não salvou.
    Item {
        visible: bloco.estado !== ""
        implicitWidth: 38
        implicitHeight: 38
        Layout.alignment: Qt.AlignVCenter
        BusyIndicator {
            anchors.fill: parent
            running: bloco.estado === "salvando"
            visible: running
            palette.dark: cor.texto
        }
        Rectangle {
            anchors.fill: parent
            radius: 19
            visible: bloco.estado === "ok" || bloco.estado === "erro"
            color: bloco.estado === "ok" ? "#1b5e20" : "#b71c1c"
            Text {
                anchors.centerIn: parent
                text: bloco.estado === "ok" ? "✔" : "✖"
                color: "#ffffff"
                font.pixelSize: 20
                font.bold: true
            }
        }
    }
    BotaoPrincipal {
        visible: ficha.podeEditar
        texto: "SALVAR"
        cor: bloco.cor
        implicitWidth: 220
        onClicado: {
            if (bloco.estado === "salvando")
                return
            bloco.estado = "salvando"
            pausa.start()     // dá tempo de desenhar o "carregando" antes de gravar
        }
    }
    Timer {
        id: pausa
        interval: 60
        onTriggered: {
            let gravou = false
            try {
                gravou = ficha.salvar() === true
            } catch (erro) {
                gravou = false      // nunca deixar o "carregando" girando para sempre
            }
            bloco.estado = gravou ? "ok" : "erro"
            ponte.avisar(gravou ? "Salvo" : "Não salvou", gravou)
            if (gravou)
                limpar.start()
        }
    }
    Timer { id: limpar; interval: 3000; onTriggered: bloco.estado = "" }
    Connections {
        target: ficha
        function onCarregou() { bloco.estado = "" }
    }
}
