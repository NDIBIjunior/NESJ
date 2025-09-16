document.addEventListener('DOMContentLoaded', function() {
    // Éléments DOM
    const filterClass = document.getElementById('filter-class');
    const filterPeriod = document.getElementById('filter-period');
    const filterSubject = document.getElementById('filter-subject');
    const loadGradesBtn = document.getElementById('load-grades-btn');
    const saveGradesBtn = document.getElementById('save-grades-btn');
    const generateReportsBtn = document.getElementById('generate-reports-btn');
    const gradesFormContainer = document.getElementById('grades-form-container');
    const reportCardsContainer = document.getElementById('report-cards-container');
    const gradesTableBody = document.getElementById('grades-table-body');
    const modal = document.getElementById('report-card-modal');
    const closeModal = document.querySelector('.close');
    const reportCardContent = document.getElementById('report-card-content');
    const printReportBtn = document.getElementById('print-report-btn');
    
    let currentClassId = null;
    let currentPeriodId = null;
    let currentSubjectId = null;
    
    // Charger les matières quand une classe est sélectionnée
    filterClass.addEventListener('change', function() {
        const classId = this.value;
        currentClassId = classId;
        
        if (classId) {
            fetch(`/gestion/api/subjects/?class_id=${classId}`)
                .then(response => response.json())
                .then(subjects => {
                    filterSubject.innerHTML = '<option value="">Sélectionnez une matière</option>';
                    subjects.forEach(subject => {
                        const option = document.createElement('option');
                        option.value = subject.id;
                        option.textContent = `${subject.name} (Coef. ${subject.coefficient})`;
                        filterSubject.appendChild(option);
                    });
                    filterSubject.disabled = false;
                    updateLoadButtonState();
                });
        } else {
            filterSubject.innerHTML = '<option value="">Sélectionnez d\'abord une classe</option>';
            filterSubject.disabled = true;
            updateLoadButtonState();
        }
    });
    
    // Mettre à jour l'état du bouton de chargement
    function updateLoadButtonState() {
        loadGradesBtn.disabled = !(filterClass.value && filterPeriod.value && filterSubject.value);
    }
    
    filterPeriod.addEventListener('change', updateLoadButtonState);
    filterSubject.addEventListener('change', updateLoadButtonState);
    
    // Charger les notes
    loadGradesBtn.addEventListener('click', function() {
        currentPeriodId = filterPeriod.value;
        currentSubjectId = filterSubject.value;
        
        fetch(`/gestion/api/get-grades/?class_id=${currentClassId}&period_id=${currentPeriodId}&subject_id=${currentSubjectId}`)
            .then(response => response.json())
            .then(data => {
                if (data.grades) {
                    displayGrades(data.grades);
                    gradesFormContainer.style.display = 'block';
                    reportCardsContainer.style.display = 'none';
                }
            })
            .catch(error => {
                console.error('Erreur:', error);
                alert('Erreur lors du chargement des notes');
            });
    });
    
    // Afficher les notes dans le tableau
    function displayGrades(grades) {
        gradesTableBody.innerHTML = '';
        
        grades.forEach(grade => {
            const row = document.createElement('tr');
            
            row.innerHTML = `
                <td>${grade.student_name}</td>
                <td>
                    <input type="number" min="0" max="20" step="0.25" 
                           value="${grade.score || ''}" 
                           data-student-id="${grade.student_id}"
                           class="score-input">
                </td>
                <td>
                    <textarea data-student-id="${grade.student_id}" 
                              class="comment-input" 
                              placeholder="Commentaire">${grade.comment || ''}</textarea>
                </td>
                <td>
                    <button class="btn btn-sm btn-outline view-report" 
                            data-student-id="${grade.student_id}"
                            ${grade.score ? '' : 'disabled'}>
                        <i class="fas fa-eye"></i> Bulletin
                    </button>
                </td>
            `;
            
            gradesTableBody.appendChild(row);
        });
        
        // Ajouter les écouteurs d'événements pour les boutons de bulletin
        document.querySelectorAll('.view-report').forEach(btn => {
            btn.addEventListener('click', function() {
                const studentId = this.getAttribute('data-student-id');
                viewReportCard(studentId, currentPeriodId);
            });
        });
    }
    
    // Enregistrer les notes
    saveGradesBtn.addEventListener('click', function() {
        const scores = document.querySelectorAll('.score-input');
        const comments = document.querySelectorAll('.comment-input');
        
        const grades = [];
        scores.forEach(input => {
            if (input.value) {
                grades.push({
                    student_id: input.getAttribute('data-student-id'),
                    score: parseFloat(input.value),
                    comment: Array.from(comments).find(c => 
                        c.getAttribute('data-student-id') === input.getAttribute('data-student-id')
                    ).value
                });
            }
        });
        
        fetch('/gestion/api/save-grades/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCookie('csrftoken')
            },
            body: JSON.stringify({
                period_id: currentPeriodId,
                subject_id: currentSubjectId,
                grades: grades
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                alert('Notes enregistrées avec succès');
                // Activer les boutons de bulletin
                document.querySelectorAll('.view-report').forEach(btn => {
                    btn.disabled = false;
                });
            } else {
                alert('Erreur: ' + data.error);
            }
        })
        .catch(error => {
            console.error('Erreur:', error);
            alert('Erreur lors de l\'enregistrement des notes');
        });
    });
    
    // Générer les bulletins
    generateReportsBtn.addEventListener('click', function() {
        if (!currentClassId || !currentPeriodId) {
            alert('Veuillez sélectionner une classe et une période');
            return;
        }
        
        if (!confirm('Générer les bulletins pour toute la classe?')) {
            return;
        }
        
        fetch('/gestion/api/generate-report-cards/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCookie('csrftoken')
            },
            body: JSON.stringify({
                class_id: currentClassId,
                period_id: currentPeriodId
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                alert('Bulletins générés avec succès');
                loadReportCards();
            } else {
                alert('Erreur: ' + data.error);
            }
        })
        .catch(error => {
            console.error('Erreur:', error);
            alert('Erreur lors de la génération des bulletins');
        });
    });
    
    // Charger et afficher les bulletins
    function loadReportCards() {
        // Ici, vous devriez appeler une API pour récupérer les bulletins
        // Pour l'instant, nous allons simplement afficher un message
        reportCardsContainer.style.display = 'block';
        reportCardsContainer.querySelector('.students-list').innerHTML = `
            <div style="text-align: center; padding: 20px;">
                <p>Les bulletins ont été générés. Utilisez les boutons "Bulletin" pour les visualiser.</p>
            </div>
        `;
    }
    
    // Visualiser un bulletin
    function viewReportCard(studentId, periodId) {
        fetch(`/gestion/api/report-card/${studentId}/${periodId}/`)
            .then(response => response.json())
            .then(data => {
                if (data.error) {
                    alert(data.error);
                    return;
                }
                
                displayReportCard(data);
                modal.style.display = 'block';
            })
            .catch(error => {
                console.error('Erreur:', error);
                alert('Erreur lors du chargement du bulletin');
            });
    }
    
    // Afficher le bulletin dans le modal
    function displayReportCard(data) {
        let gradesHtml = '';
        data.grades.forEach(grade => {
            gradesHtml += `
                <tr>
                    <td>${grade.subject}</td>
                    <td>${grade.coefficient}</td>
                    <td>${grade.score}/20</td>
                    <td>${grade.comment || '-'}</td>
                </tr>
            `;
        });
        
        reportCardContent.innerHTML = `
            <div class="report-card">
                <div class="report-card-header">
                    <h1>BULLETIN SCOLAIRE</h1>
                    <h2>${data.period} - ${data.student.classroom}</h2>
                </div>
                
                <div class="report-card-student">
                    <p><strong>Élève:</strong> ${data.student.name}</p>
                </div>
                
                <table class="report-card-table">
                    <thead>
                        <tr>
                            <th>Matière</th>
                            <th width="80">Coefficient</th>
                            <th width="100">Note</th>
                            <th>Appréciation</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${gradesHtml}
                    </tbody>
                </table>
                
                <div class="report-card-summary">
                    <p><strong>Moyenne générale:</strong> ${data.overall_average}/20</p>
                    <p><strong>Rang dans la classe:</strong> ${data.class_rank}ème</p>
                    <p><strong>Appréciation générale:</strong> ${data.general_comment}</p>
                </div>
                
                <div class="report-card-footer">
                    <p>Bulletin généré le ${data.generation_date}</p>
                </div>
            </div>
        `;
    }
    
    // Gestion du modal
    closeModal.addEventListener('click', function() {
        modal.style.display = 'none';
    });
    
    window.addEventListener('click', function(event) {
        if (event.target === modal) {
            modal.style.display = 'none';
        }
    });
    
    // Imprimer le bulletin
    printReportBtn.addEventListener('click', function() {
        window.print();
    });
    
    // Fonction utilitaire pour récupérer le cookie CSRF
    function getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }
});