
// 1. Load Username
function loadUsername() {
    fetch("/user")
        .then(response => response.json())
        .then(data => {
            document.getElementById("username").textContent =
                "Welcome, " + data.username;
        })
        .catch(error => console.log(error));
}


// 2. Upload File
document.getElementById("uploadForm").addEventListener("submit", function(event) {
    event.preventDefault();

    const formData = new FormData(this);
    const message = document.getElementById("uploadMessage");

    message.textContent = "Uploading...";
    message.className = "uploading";

    fetch("/upload", {
        method: "POST",
        body: formData
    })
    .then(async response => {
        const result = await response.text();

        if (!response.ok) {
            throw new Error(result);
        }

        return result;
    })
    .then(result => {
        message.textContent = result;
        message.className = "success-message";

        document.getElementById("uploadForm").reset();

        loadFiles();
        loadStorage();
    })
    .catch(error => {
        message.textContent = error.message;
        message.className = "error-message";
    });
});


// 3. Search Files
function searchFiles() {
    const value = document.getElementById("searchInput").value.toLowerCase();

    document.querySelectorAll("#fileList li").forEach(item => {
        item.style.display =
            item.dataset.filename.toLowerCase().includes(value)
            ? "flex" : "none";
    });
}


// 4. Rename File
function renameFile(oldName) {
    const newName = prompt("Enter the new file name:", oldName);

    if (newName === null || newName.trim() === "") {
        return;
    }

    fetch("/rename/" + encodeURIComponent(oldName), {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            new_name: newName.trim()
        })
    })
    .then(async response => {
        const result = await response.text();

        if (!response.ok) {
            throw new Error(result);
        }

        return result;
    })
    .then(result => {
        alert(result);
        loadFiles();
    })
    .catch(error => {
        alert(error.message);
    });
}


// 5. Load Files
function loadFiles() {
    fetch("/files")
        .then(response => response.json())
        .then(files => {
            document.getElementById("fileCount").textContent = files.length;

            const fileList = document.getElementById("fileList");
            fileList.innerHTML = "";

            files.forEach(file => {
                const li = document.createElement("li");
                li.dataset.filename = file;

                // File Name
                const name = document.createElement("span");
                name.textContent = file;

                // Download Button
                const download = document.createElement("a");
                download.href = "/download/" + encodeURIComponent(file);
                download.textContent = "Download";

                // Rename Button
                const rename = document.createElement("button");
                rename.textContent = "Rename";
                rename.className = "rename-btn";
                rename.onclick = function() {
                    renameFile(file);
                };

                // Delete Button
                const del = document.createElement("button");
                del.textContent = "Delete";
                del.className = "delete-btn";

                del.onclick = function() {
                    if (confirm("Are you sure you want to delete this file?")) {
                        fetch("/delete/" + encodeURIComponent(file), {
                            method: "POST"
                        })
                        .then(response => response.text())
                        .then(result => {
                            if (result === "File deleted successfully!") {
                                loadFiles();
                                loadStorage();
                            } else {
                                alert(result);
                            }
                        });
                    }
                };

                li.appendChild(name);
                li.appendChild(download);
                li.appendChild(rename);
                li.appendChild(del);

                fileList.appendChild(li);
            });

            searchFiles();
        })
        .catch(error => console.log(error));
}


// 6. Load Storage
function loadStorage() {
    fetch("/storage")
        .then(response => response.json())
        .then(data => {
            const used = data.used_bytes;
            const total = data.total_mb * 1024 * 1024;

            const percentage = total > 0
                ? Math.min((used / total) * 100, 100)
                : 0;

            const remaining = Math.max(total - used, 0);

            function formatSize(bytes) {
                return (bytes / (1024 * 1024)).toFixed(2) + " MB";
            }

            document.getElementById("storageText").textContent =
                formatSize(used) + " / " + formatSize(total);

            document.getElementById("storageProgress").style.width =
                percentage + "%";

            document.getElementById("remainingStorage").textContent =
                formatSize(remaining) + " remaining (" +
                percentage.toFixed(1) + "% used)";
        })
        .catch(error => {
            document.getElementById("storageText").textContent =
                "Storage unavailable";

            console.log(error);
        });
}


// 7. Search Event
document.getElementById("searchInput").addEventListener("input", searchFiles);


// 8. Load User Profile
function loadProfile() {
    fetch("/profile")
        .then(response => response.json())
        .then(data => {
            document.getElementById("profileUsername").value =
                data.username;

            document.getElementById("profileEmail").value =
                data.email;
        })
        .catch(error => console.log(error));
}


// 9. Update User Profile
function updateProfile() {
    const username = document.getElementById("profileUsername").value;
    const email = document.getElementById("profileEmail").value;

    fetch("/update-profile", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            username: username,
            email: email
        })
    })
    .then(response => response.text())
    .then(result => {
        document.getElementById("profileMessage").textContent = result;

        loadUsername();
        loadProfile();
    })
    .catch(error => console.log(error));
}


// 10. Change Password
function changePassword() {
    const currentPassword =
        document.getElementById("currentPassword").value;

    const newPassword =
        document.getElementById("newPassword").value;

    const confirmPassword =
        document.getElementById("confirmPassword").value;

    fetch("/change-password", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            current_password: currentPassword,
            new_password: newPassword,
            confirm_password: confirmPassword
        })
    })
    .then(response => response.text().then(message => {
        if (!response.ok) {
            throw new Error(message);
        }
        return message;
    }))
    .then(result => {
        document.getElementById("passwordMessage").textContent = result;

        document.getElementById("currentPassword").value = "";
        document.getElementById("newPassword").value = "";
        document.getElementById("confirmPassword").value = "";
    })
    .catch(error => {
        document.getElementById("passwordMessage").textContent =
            error.message;
    });
}


// 11. Load Dashboard
loadUsername();
loadProfile();
loadFiles();
loadStorage();
