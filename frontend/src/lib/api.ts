export class ApiError extends Error {
	status: number;

	constructor(message: string, status: number) {
		super(message);
		this.status = status;
	}
}

export async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
	const headers = new Headers(options.headers);
	if (options.body && !headers.has('Content-Type')) {
		headers.set('Content-Type', 'application/json');
	}

	const response = await fetch(path, {
		...options,
		headers,
		credentials: 'include'
	});

	if (!response.ok) {
		let message = `Error ${response.status}`;
		try {
			const data = await response.json();
			if (typeof data?.detail === 'string') {
				message = data.detail;
			} else if (Array.isArray(data?.detail)) {
				message = data.detail.map((e: { msg?: string }) => e.msg ?? 'Dato inválido').join('. ');
			}
		} catch {
			// Ignora error de parseo JSON en respuestas no-JSON
		}
		throw new ApiError(message, response.status);
	}

	if (response.status === 204) {
		return undefined as T;
	}
	return (await response.json()) as T;
}

export function formatDateTime(iso: string | null | undefined): string {
	if (!iso) return '—';
	return new Date(iso).toLocaleString('es-AR', {
		dateStyle: 'short',
		timeStyle: 'short'
	});
}

export function formatDate(iso: string | null | undefined): string {
	if (!iso) return '—';
	return new Date(iso).toLocaleDateString('es-AR');
}
