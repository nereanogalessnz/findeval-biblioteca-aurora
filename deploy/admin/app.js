let token = "";

const $ = id => document.getElementById(id);

async function api(ruta, metodo = "GET", datos = null) {
    const headers = {"Content-Type": "application/json"};

    if (token) {
        headers.Authorization = "Bearer " + token;
    }

    const respuesta = await fetch("/api/" + ruta, {
        method: metodo,
        headers: headers,
        body: datos ? JSON.stringify(datos) : undefined
    });

    if (respuesta.status === 503) {
        throw new Error("Base de datos temporalmente no disponible");
    }

    let resultado;

    try {
        resultado = await respuesta.json();
    } catch (error) {
        throw new Error("Servicio temporalmente no disponible");
    }

    if (!respuesta.ok) {
        throw new Error(resultado.error || "Error de acceso");
    }

    return resultado;
}

$("form-login").addEventListener("submit", async e => {
    e.preventDefault();

    try {
        const resultado = await api("login", "POST", {
            email: $("email").value,
            password: $("password").value
        });

        token = resultado.token;
        $("usuario").textContent = "Usuario: " + resultado.usuario;
        $("login").hidden = true;
        $("panel").hidden = false;
        $("mensaje").textContent = "Sesión iniciada correctamente";
    } catch (error) {
        $("mensaje").textContent = error.message;
    } finally {
        $("password").value = "";
    }
});

async function consultar(ruta) {
    $("mensaje").textContent = "Consultando...";
    $("resultados").textContent = "";

    try {
        const resultado = await api(ruta);
        $("resultados").textContent = JSON.stringify(resultado, null, 2);
        $("mensaje").textContent = "Consulta realizada correctamente";
    } catch (error) {
        $("mensaje").textContent = error.message;
    }
}

$("socios").addEventListener("click", () => consultar("socios"));

$("vencidos").addEventListener("click", () => consultar("vencidos"));

$("logout").addEventListener("click", async () => {
    try {
        await api("logout", "POST");
        token = "";
        $("panel").hidden = true;
        $("login").hidden = false;
        $("resultados").textContent = "";
        $("usuario").textContent = "";
        $("mensaje").textContent = "Sesión cerrada correctamente";
    } catch (error) {
        $("mensaje").textContent = error.message;
    }
});
