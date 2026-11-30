// Barra de rolagem fina e arredondada, na cor do tema.
// Usa o estilo "Basic": o estilo nativo do Windows ignorava o fundo e desenhava um trilho
// cinza-claro (#efefef), que aparecia branco no modo escuro.
import QtQuick
import QtQuick.Controls.Basic as B

B.ScrollBar {
    id: barra
    policy: B.ScrollBar.AsNeeded
    width: 10
    background: Item {}
    contentItem: Rectangle {
        implicitWidth: 6; radius: 3
        color: cor.dica
        opacity: barra.pressed ? 0.9 : (barra.hovered ? 0.7 : 0.45)
    }
}
