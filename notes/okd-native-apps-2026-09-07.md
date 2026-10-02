# Native BKC and rx-demo on server2

User explicitly asked to finish native BKC/rx-demo after edge storage and to
keep all deployments reviewable as BKC pipelines. Work is through primary BKC
behind bkc.lab (OpenStack host10.20.0.232, container14267dce5fb2), pipeline
`okd-native-apps`. Source endpoint bkc.lab is preserved; separate native routes.

Sources: BKC working-tree snapshot at Git3fb2fe20311b273d193d7cd75be174f1db90b40f
(dirty); rx-demo clean Git90594fe (full SHA and bundle hashes in sources.json).
Source-only asset bundles deliberately exclude keys/runtime data. Private seed
copies primary runtime with SQLite online backup. BKC user DB integrity passed,
one user copied. BKC runs web with Flask reload/no debugger, normal/slow RQ
workers, and separate Redis. Source/runtime live on a100GiB PVC; no Git mirror
or NFS mapper integration has been claimed as deployed.

Storage: explicit static Retain local PVs on /var/hpvolumes/apps, class
bkc-app-local, node affinity openshift01. Registry40GiB, BKC100GiB, BKCRedis8GiB,
SQL20GiB, RabbitMQ8GiB, rxRedis4GiB. VM HPP reports whole filesystem capacity per
PV, so it was not used for quota-controlled application volumes. Root mount
source verified /dev/mapper/bkc_storage-vm_disks before creating directories.

OKD registry enabled, persistent RWO/Recreate/one replica. Factory trusts the
router CA and pins app image digests. Private route hostname added to factory
/etc/hosts, scoped image-publisher service account tokens used for pushes.
Cluster image-registry operator AvailableTrue/ProgressingFalse/DegradedFalse.

Runs:
- 25805863-392a-4265-9b3d-956f2a7c6334: storage/registry completed; image build
  failed because old primary image tag auzix-intake-555a2d8-factory was missing
  from edge registry. Corrected to verified available manifest digest
  sha256:767f323e507aaa514f57a975de892468a6cc752b1b87e16553454a867891777a.
- 6f424221-6b5c-4685-be56-05b4d64ad0e4: built/pushed BKC, rx .NET restore stalled.
  Confirmed host NuGet HTTP200, Podman bridge DNS failure, host-network container
  HTTP200. Terminated only the stalled build; pipeline now builds --network=host.
- 690ac0e4-d9ca-44b4-a545-04e48d336f61: all5 images built/pushed, BKC deployed
  healthy. SQL executable failed with Operation not permitted under dropALL.
  oc debug proved file capability cap_net_bind_service=ep. Existing nonroot-v2
  SCC allows NET_BIND_SERVICE; added only that capability to SQL's dedicated
  service account workload, UID10001/fsGroup10001,2Gi memory request/3Gi limit.
  Stopped superseded rollout wait and resumed at rx-demo.
- f214b1d8-afe8-4819-b9d4-34b147007d10: all applications, public readiness and
  prescription approval passed; native worker proof failed because kubelet's
  fsGroup handling widened SSH key permissions to 0660. OpenSSH rejected the key.
  Pipeline fix uses OnRootMismatch plus startup chmod 0700 keys/0600 key files.
- 5ede25bb-ffb4-47cc-b3ab-7d69c5f3ad00: resumed at bkc, complete 21:59 UTC.
  New pods retain key mode 0600. All public readiness checks passed. Synthetic
  prescription bkc-okd-5ede25bb reached Approved. Native BKC worker completed
  edge-storage-status run 44678b20-11f0-41d7-8be1-7bf5078debe3 with SSH access.
  All five application PVCs Bound; four BKC and eight rx pods Ready, zero restarts.
  Browser screenshots saved in docs/images/okd-native-apps-20260907/.

Endpoints: bkc-okd.lab.auzietek.com, rx-okd.lab.auzietek.com,
rx-api-okd.lab.auzietek.com. Reuses private-transfer lab wildcard certificate,
existing edge->IPFireRED10443->server2 ingress. Nginx config is tested and rolled
out through Swarm with previous config retained. DNS uses existing ns1 lab-map
helper. Factory payloads/receipts at /var/lib/bkc/okd/native-apps/runs/<run-id>;
image digest map /var/lib/bkc/okd/native-apps/images.json.

Final verification also triggers edge-storage-status through the native BKC
web pod and waits for its native worker to complete it. That proves actual
queue/SSH/pipeline execution beyond HTTP readiness. It creates one synthetic
rx prescription approval and waits for the projected read model.
