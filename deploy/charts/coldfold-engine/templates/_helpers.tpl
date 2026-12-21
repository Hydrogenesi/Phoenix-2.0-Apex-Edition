{{/* Chart name, truncated to the 63-character DNS label limit. */}}
{{- define "coldfold-engine.name" -}}
{{- .Chart.Name | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{/* Full name: release name, plus chart name unless the release name already contains it.
     CronJob names are capped at 52 characters (Kubernetes appends an 11-character suffix). */}}
{{- define "coldfold-engine.fullname" -}}
{{- if contains .Chart.Name .Release.Name -}}
{{- .Release.Name | trunc 52 | trimSuffix "-" -}}
{{- else -}}
{{- printf "%s-%s" .Release.Name .Chart.Name | trunc 52 | trimSuffix "-" -}}
{{- end -}}
{{- end -}}

{{- define "coldfold-engine.selectorLabels" -}}
app.kubernetes.io/name: {{ include "coldfold-engine.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end -}}

{{- define "coldfold-engine.labels" -}}
helm.sh/chart: {{ printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
{{ include "coldfold-engine.selectorLabels" . }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
app.kubernetes.io/part-of: cold-fold
{{- with .Values.release.environment }}
hydrogenesi.github.io/environment: {{ . | quote }}
{{- end }}
{{- end -}}

{{- define "coldfold-engine.serviceAccountName" -}}
{{- if .Values.serviceAccount.create -}}
{{- default (include "coldfold-engine.fullname" .) .Values.serviceAccount.name -}}
{{- else -}}
{{- default "default" .Values.serviceAccount.name -}}
{{- end -}}
{{- end -}}

{{/*
Image reference, in priority order:
  1. digest from release.yaml   -> repository@sha256:...   (always wins)
  2. image.tag                  -> repository:tag          (only if requireDigest is false)
  3. otherwise                  -> fail: nothing approved for this environment
*/}}
{{- define "coldfold-engine.image" -}}
{{- $name := .Values.image.name -}}
{{- $images := (.Values.release | default dict).images | default dict -}}
{{- $entry := get $images $name | default dict -}}
{{- $repo := $entry.repository | default .Values.image.repository -}}
{{- if ne $repo (lower $repo) -}}
{{- fail (printf "Image repository for %s must be lowercase (GHCR requirement): %s" $name $repo) -}}
{{- end -}}
{{- $digest := $entry.digest | default "" -}}
{{- if $digest -}}
{{- if not (regexMatch "^sha256:[a-f0-9]{64}$" $digest) -}}
{{- fail (printf "Malformed digest for %s in release.yaml: %s" $name $digest) -}}
{{- end -}}
{{- printf "%s@%s" $repo $digest -}}
{{- else if and .Values.image.tag (not .Values.image.requireDigest) -}}
{{- printf "%s:%s" $repo .Values.image.tag -}}
{{- else if .Values.image.requireDigest -}}
{{- fail (printf "No approved image for %s: release.yaml has no digest, and this environment requires one." $name) -}}
{{- else -}}
{{- fail (printf "No approved image for %s: release.yaml has no digest, and image.tag is unset." $name) -}}
{{- end -}}
{{- end -}}
