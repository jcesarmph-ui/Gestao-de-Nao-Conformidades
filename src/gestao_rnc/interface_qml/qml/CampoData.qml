// Campo de data e hora (dd/mm/aaaa hh:mm) com o ícone de calendário: escolher o dia escreve a
// data e mantém a hora digitada. Dá para digitar direto.
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

RowLayout {
    id: seletor
    property var cor: ponte.cores
    property string chave
    property string formato: "dd/mm/aaaa hh:mm"
    spacing: 6

    function doisDigitos(n) { return (n < 10 ? "0" : "") + n }
    // Escreve o dia escolhido mantendo a hora que já estava digitada.
    function escolherDia(d) {
        const hora = campo.texto.trim().slice(10).trim()
        const txt = doisDigitos(d.getDate()) + "/" + doisDigitos(d.getMonth() + 1) + "/"
                  + d.getFullYear()
        campo.texto = hora ? txt + " " + hora : txt
        calendario.close()
    }

    Campo {
        id: campo
        chave: seletor.chave
        dica: seletor.formato
        Layout.fillWidth: true
    }
    Rectangle {
        visible: ficha.podeEditar
        implicitWidth: 42
        implicitHeight: 42
        radius: 21
        color: toque.containsMouse ? cor.mouse : "transparent"
        Image {
            anchors.centerIn: parent
            width: 24
            height: 24
            sourceSize: Qt.size(48, 48)
            source: ponte.icone("calendar_month", cor.texto)
        }
        MouseArea {
            id: toque
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: {
                const partes = campo.texto.trim().slice(0, 10).split("/")
                let dia = new Date()
                if (partes.length === 3)
                    dia = new Date(Number(partes[2]), Number(partes[1]) - 1, Number(partes[0]))
                calendario.mes = isNaN(dia.getTime()) ? new Date() : dia
                calendario.open()
            }
        }
        ToolTip.visible: toque.containsMouse
        ToolTip.text: "Abrir o calendário (ou digite no campo: " + seletor.formato + ")"
        ToolTip.delay: 500
    }

    Popup {
        id: calendario
        property date mes: new Date()
        y: 46
        x: campo.x
        padding: 14
        // Fecha ao clicar fora do próprio calendário (o padrão considerava "fora" tudo o que
        // estivesse abaixo do campo, e o clique no dia fechava o calendário antes de valer).
        closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
        background: Rectangle { color: cor.cartao; radius: 16; border.color: cor.linha }
        contentItem: ColumnLayout {
            spacing: 6
            RowLayout {
                Layout.fillWidth: true
                Botao {
                    texto: "‹"
                    onClicado: calendario.mes = new Date(calendario.mes.getFullYear(),
                                                         calendario.mes.getMonth() - 1, 1)
                }
                Text {
                    Layout.fillWidth: true
                    horizontalAlignment: Text.AlignHCenter
                    text: calendario.mes.toLocaleDateString(Qt.locale("pt_BR"), "MMMM yyyy")
                    color: cor.texto
                    font.pixelSize: 16
                    font.bold: true
                }
                Botao {
                    texto: "›"
                    onClicado: calendario.mes = new Date(calendario.mes.getFullYear(),
                                                         calendario.mes.getMonth() + 1, 1)
                }
            }
            DayOfWeekRow {
                locale: Qt.locale("pt_BR")
                Layout.fillWidth: true
                delegate: Text {
                    required property string shortName
                    text: shortName
                    color: cor.dica
                    font.pixelSize: 13
                    horizontalAlignment: Text.AlignHCenter
                }
            }
            MonthGrid {
                id: grade
                month: calendario.mes.getMonth()
                year: calendario.mes.getFullYear()
                locale: Qt.locale("pt_BR")
                Layout.preferredWidth: 300
                delegate: Rectangle {
                    required property var model
                    implicitWidth: 40
                    implicitHeight: 34
                    radius: 17
                    color: area.containsMouse ? cor.mouse : "transparent"
                    Text {
                        anchors.centerIn: parent
                        text: model.day
                        font.pixelSize: 15
                        color: model.month === grade.month ? cor.texto : cor.linha
                        font.bold: model.today
                    }
                    MouseArea {
                        id: area
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: seletor.escolherDia(model.date)
                    }
                }
            }
        }
    }
}
