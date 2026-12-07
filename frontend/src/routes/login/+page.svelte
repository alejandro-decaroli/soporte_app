<script lang="ts">
	import { goto } from '$app/navigation';
	import { ApiError } from '$lib/api';
	import { auth } from '$lib/stores/auth.svelte';
	import { LogIn } from 'lucide-svelte';

	let email = $state('');
	let password = $state('');
	let loading = $state(false);
	let errorMsg = $state('');

	async function handleSubmit(event: SubmitEvent) {
		event.preventDefault();
		errorMsg = '';
		loading = true;
		try {
			const user = await auth.login(email, password);
			if (user.role === 'it_staff' || user.role === 'admin') {
				await goto('/sistemas');
			} else {
				await goto('/');
			}
		} catch (e) {
			errorMsg = e instanceof ApiError ? e.message : 'No se pudo iniciar sesión.';
		} finally {
			loading = false;
		}
	}
</script>

<div class="mx-auto mt-6 max-w-md rounded-2xl border border-slate-200 bg-white p-6 shadow-xs sm:p-8">
	<div class="mb-6 space-y-1">
		<h1 class="text-xl font-bold text-slate-900">Ingresar con Perfil</h1>
		<p class="text-sm text-slate-600">
			Para empleados con permisos avanzados o personal del equipo de Sistemas.
		</p>
	</div>

	{#if errorMsg}
		<div class="mb-4 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
			{errorMsg}
		</div>
	{/if}

	<form onsubmit={handleSubmit} class="space-y-4">
		<div>
			<label for="login-email" class="mb-1 block text-xs font-medium text-slate-700">Email</label>
			<input
				id="login-email"
				type="email"
				required
				bind:value={email}
				placeholder="usuario@empresa.local"
				class="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
			/>
		</div>
		<div>
			<label for="login-pass" class="mb-1 block text-xs font-medium text-slate-700">Contraseña</label>
			<input
				id="login-pass"
				type="password"
				required
				bind:value={password}
				class="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
			/>
		</div>

		<button
			type="submit"
			disabled={loading}
			class="flex w-full items-center justify-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
		>
			<LogIn class="h-4 w-4" />
			{loading ? 'Ingresando...' : 'Ingresar'}
		</button>
	</form>
</div>
