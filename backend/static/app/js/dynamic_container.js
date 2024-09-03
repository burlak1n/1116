function setContainerHeight(rowsNumSm) {
    const container = document.getElementById('dynamic-container');

    if (rowsNumSm > 8) {
        container.style.height = '48rem';
    } else {
        container.style.height = '33rem';
    }
}
