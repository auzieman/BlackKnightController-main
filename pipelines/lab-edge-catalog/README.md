# Edge service catalog

Publishes the current edge landing page through prepare → apply → verify.
The reviewed deploy/lab-edge/index.html is mirrored in templates/index.html.j2;
keep them synchronized when editing. The dispatcher renders the template and
atomically stages executable publication code and HTML with a per-run receipt.

The page lists native BKC/rx-demo, OKD, the Kubernetes Grafana overview and the
current lab roles. Seven former ESXi destinations are grey non-interactive cards
with explicit Deplatformed status. They have no href, keyboard link or hover
navigation. Planned services are identified separately from deployed services.

Apply changes only the HTML Docker config on lab-edge_nginx. Existing routes,
ports, secrets and other configs remain attached. The previous HTML is retained
in a private receipt and the old Docker config remains available. Swarm automatic
rollback is enabled. Verification compares the served HTML, checks the new app
links and asserts no retired ESXi cards remain clickable.

Receipts: /var/lib/bkc/edge-catalog/runs/<run-id> on edge. The temporary executable
is removed after verification; the before/after HTML and receipt remain.

Publication run: 186b17b8-4fbe-4d66-bec0-09b923ce02e3. Browser acceptance and
receipt are recorded in the weekend walkthrough after completion.

Final verification e8400c11-bd19-4048-9005-ba6862a55038 accepted seven disabled
retired cards and21 active links. Browser rendering passed; primary/native BKC,
rx, Grafana and Portainer all returned200 after the rollout. The retry made no
HTML config change because the live page already matched after whitespace
normalization.
