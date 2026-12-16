{{- define "chaos-platform.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" }}
{{- end }}

{{- define "chaos-platform.fullname" -}}
{{- printf "%s-%s" .Release.Name (include "chaos-platform.name" .) | trunc 63 | trimSuffix "-" }}
{{- end }}

{{- define "chaos-platform.labels" -}}
helm.sh/chart: {{ .Chart.Name }}-{{ .Chart.Version }}
app.kubernetes.io/name: {{ include "chaos-platform.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{- end }}

{{- define "chaos-platform.selectorLabels" -}}
app.kubernetes.io/name: {{ include "chaos-platform.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}
