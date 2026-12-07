{{- define "service-ingress.name" -}}
{{- required "service-ingress: .Values.name is required" .Values.name -}}
{{- end -}}

{{- define "service-ingress.backend" -}}
{{- default (include "service-ingress.name" .) .Values.backend -}}
{{- end -}}

{{- define "service-ingress.tsHost" -}}
{{- default (printf "%s.%s" (include "service-ingress.name" .) .Values.tailscaleDomain) .Values.tsHost -}}
{{- end -}}

{{- define "service-ingress.lanHost" -}}
{{- default (printf "%s.%s" (include "service-ingress.name" .) .Values.lanDomain) .Values.lanHost -}}
{{- end -}}
