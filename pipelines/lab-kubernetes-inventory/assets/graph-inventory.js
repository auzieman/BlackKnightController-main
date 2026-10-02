    // BKC_KUBE_GRAPH_BEGIN
    Object.assign(expansionPacks, elements.inventoryPacks || {});
    // Old curated ESXi expansion must not override observed server2 ownership.
    const okdRoot = (elements.nodes || []).find(n => n.data.id === 'kube:okd-server2:cluster');
    if (okdRoot) {
        Object.values(expansionPacks).forEach(pack => {
            (pack.nodes || []).forEach(data => {
                if (data.id === 'host:server2') Object.assign(data, {
                    label: 'server2\nOKD', platform: 'OpenShift / OKD', role: 'Native Kubernetes workloads',
                    ip: '10.20.0.241', breadcrumb: 'server2 › OKD', last_seen: okdRoot.data['captured at']
                });
            });
        });
        expansionPacks['host:server2'] = { summary: 'Observed server2 OKD inventory.', nodes: [okdRoot.data], edges: [['host:server2',okdRoot.data.id,'hosts']] };
        const server = cy.getElementById('host:server2');
        if (server.length) server.data({ label: 'server2\nOKD', platform: 'OpenShift / OKD', ip: '10.20.0.241', role: 'Native Kubernetes workloads', iconLabel:'▤\nserver2\nOKD' });
    }
    cy.on('tap', 'node', event => {
        const data = event.target.data();
        if (data.inventory) openCurrent.href = data.kind === 'inventory-group'
            ? '/inventory?q=' + encodeURIComponent(data.cluster)
            : '/inventory?resource=' + encodeURIComponent(data.id);
    });
    markExpandableNodes();
    // BKC_KUBE_GRAPH_END
