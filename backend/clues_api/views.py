from django.http import HttpResponse, HttpResponseBadRequest, JsonResponse
from django.views.decorators.http import require_GET

from .services import cargar_choices, consultar_clues, generar_excel_bytes, generar_pptx_bytes


@require_GET
def health(request):
	return JsonResponse({"status": "ok"})


@require_GET
def choices(request):
	df = cargar_choices()
	payload = df[["value", "label"]].to_dict(orient="records")
	return JsonResponse(payload, safe=False)


@require_GET
def consulta(request):
	clues = (request.GET.get("clues") or "").strip()
	if not clues:
		return HttpResponseBadRequest("Falta el parámetro clues")

	try:
		data = consultar_clues(clues)
	except Exception as exc:
		return JsonResponse({"error": str(exc)}, status=500)
	return JsonResponse(data)


@require_GET
def descargar_excel(request):
	clues = (request.GET.get("clues") or "").strip()
	if not clues:
		return HttpResponseBadRequest("Falta el parámetro clues")

	try:
		archivo = generar_excel_bytes(clues)
	except Exception as exc:
		return JsonResponse({"error": str(exc)}, status=500)

	response = HttpResponse(
		archivo,
		content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
	)
	response["Content-Disposition"] = f'attachment; filename="datos_clues_{clues}.xlsx"'
	return response


@require_GET
def descargar_pptx(request):
	clues = (request.GET.get("clues") or "").strip()
	if not clues:
		return HttpResponseBadRequest("Falta el parámetro clues")

	try:
		archivo = generar_pptx_bytes(clues)
	except Exception as exc:
		return JsonResponse({"error": str(exc)}, status=500)

	response = HttpResponse(
		archivo,
		content_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
	)
	response["Content-Disposition"] = f'attachment; filename="reporte_productividad_{clues}.pptx"'
	return response
